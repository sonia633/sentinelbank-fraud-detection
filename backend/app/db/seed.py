"""Idempotent database seeding: roles, default users, demo customers,
accounts, and a batch of scored transactions (including fraudulent ones).

Run inside the backend container:
    python -m app.db.seed
"""
from __future__ import annotations

import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.account import Account
from app.models.customer import Customer
from app.models.enums import AccountType, TransactionType, UserRole
from app.models.transaction import Transaction
from app.models.user import Role, User
from app.schemas.transaction import TransactionCreate
from app.services import transaction_service
from app.utils.identifiers import generate_account_number

DEFAULT_USERS = [
    ("admin@sentinelbank.com", "Alice Admin", UserRole.ADMINISTRATOR, "Admin@12345"),
    ("analyst@sentinelbank.com", "Frank Analyst", UserRole.FRAUD_ANALYST, "Analyst@123"),
    ("employee@sentinelbank.com", "Eve Employee", UserRole.BANK_EMPLOYEE, "Employee@12"),
    ("auditor@sentinelbank.com", "Aaron Auditor", UserRole.AUDITOR, "Auditor@123"),
]

CUSTOMERS = [
    ("John Carter", "john.carter@example.com", "USA"),
    ("Maria Gomez", "maria.gomez@example.com", "ESP"),
    ("Liang Wei", "liang.wei@example.com", "CHN"),
    ("Fatima Noor", "fatima.noor@example.com", "ARE"),
    ("Olivier Dubois", "olivier.dubois@example.com", "FRA"),
]

COUNTRIES = ["US", "GB", "FR", "NG", "RU", "CN", "BR"]
MERCHANTS = ["Amazon", "Walmart", "Apple Store", "Shell", "Uber", "CryptoX", "QuickCash"]


def seed_roles_and_users(db: Session) -> dict[str, User]:
    roles: dict[str, Role] = {}
    for role_enum in UserRole:
        role = db.scalar(select(Role).where(Role.name == role_enum.value))
        if role is None:
            role = Role(name=role_enum.value, description=role_enum.value.replace("_", " ").title())
            db.add(role)
            db.flush()
        roles[role_enum.value] = role

    users: dict[str, User] = {}
    for email, name, role_enum, password in DEFAULT_USERS:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                full_name=name,
                hashed_password=hash_password(password),
                role_id=roles[role_enum.value].id,
                is_superuser=role_enum == UserRole.ADMINISTRATOR,
            )
            db.add(user)
        users[email] = user
    db.commit()
    return users


def seed_customers_and_accounts(db: Session) -> list[Account]:
    accounts: list[Account] = []
    for full_name, email, _country in CUSTOMERS:
        customer = db.scalar(select(Customer).where(Customer.email == email))
        if customer is None:
            customer = Customer(
                full_name=full_name,
                date_of_birth=date(1985, 1, 1),
                email=email,
                phone="+1-555-0100",
                address="123 Market Street",
                national_id=f"NID-{abs(hash(email)) % 1_000_000:06d}",
                kyc_verified=True,
            )
            db.add(customer)
            db.flush()
            account = Account(
                account_number=generate_account_number(),
                account_type=random.choice(list(AccountType)),
                balance=Decimal(random.randint(2_000, 50_000)),
                customer_id=customer.id,
            )
            db.add(account)
            db.flush()
            accounts.append(account)
        else:
            accounts.extend(customer.accounts)
    db.commit()
    return accounts


def seed_transactions(db: Session, accounts: list[Account], count: int = 120) -> None:
    if db.scalar(select(func.count()).select_from(Transaction)):
        return  # already seeded

    rng = random.Random(42)
    created: list[Transaction] = []
    for _ in range(count):
        account = rng.choice(accounts)
        suspicious = rng.random() < 0.18
        amount = Decimal(rng.randint(8_000, 25_000)) if suspicious else Decimal(rng.randint(10, 800))
        country = rng.choice(["RU", "NG", "CN"]) if suspicious else "US"
        payload = TransactionCreate(
            account_id=account.id,
            amount=amount,
            transaction_type=rng.choice(list(TransactionType)),
            merchant=rng.choice(MERCHANTS),
            location="Online",
            country=country,
            device_info=f"device-{rng.randint(1, 6)}",
            ip_address=f"10.0.0.{rng.randint(1, 254)}",
        )
        try:
            created.append(transaction_service.create_transaction(db, payload))
        except Exception:
            db.rollback()

    # Spread the historical transactions across the last 14 days so the
    # time-series charts are populated and velocity stays realistic. (The seed
    # creates them at "now"; we backdate the stored timestamps afterwards.)
    now = datetime.now(timezone.utc)
    for txn in created:
        days_ago = rng.uniform(0, 14)
        txn.timestamp = now - timedelta(days=days_ago, minutes=rng.randint(0, 1440))
    db.commit()


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_roles_and_users(db)
        accounts = seed_customers_and_accounts(db)
        seed_transactions(db, accounts)
        print("[OK] Database seeded successfully.")
        print("     Login with admin@sentinelbank.com / Admin@12345")
    finally:
        db.close()


if __name__ == "__main__":
    main()
