"""Bank account management endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.account import Account
from app.models.customer import Customer
from app.models.enums import AccountStatus, UserRole
from app.models.user import User
from app.schemas.account import AccountCreate, AccountOut, AccountStatusUpdate
from app.services.audit_service import record_audit
from app.utils.identifiers import generate_account_number

router = APIRouter(prefix="/accounts", tags=["Accounts"])

_MANAGE = require_roles(UserRole.ADMINISTRATOR, UserRole.BANK_EMPLOYEE)
_VIEW = require_roles(
    UserRole.ADMINISTRATOR, UserRole.BANK_EMPLOYEE, UserRole.FRAUD_ANALYST, UserRole.AUDITOR
)


@router.get("", response_model=list[AccountOut])
def list_accounts(
    customer_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(_VIEW),
):
    stmt = select(Account)
    if customer_id is not None:
        stmt = stmt.where(Account.customer_id == customer_id)
    return db.scalars(stmt).all()


@router.post("", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(
    payload: AccountCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_MANAGE),
):
    if db.get(Customer, payload.customer_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    account = Account(
        account_number=generate_account_number(),
        account_type=payload.account_type,
        currency=payload.currency,
        balance=payload.initial_deposit,
        customer_id=payload.customer_id,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    record_audit(
        db, user_id=user.id, action="account.create", entity_type="account",
        entity_id=account.id, ip_address=request.client.host if request.client else None,
    )
    return account


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: int, db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found")
    return account


@router.patch("/{account_id}/status", response_model=AccountOut)
def update_account_status(
    account_id: int,
    payload: AccountStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_MANAGE),
):
    """Freeze, activate, or close an account."""
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found")
    if account.status == AccountStatus.CLOSED:
        raise HTTPException(status.HTTP_409_CONFLICT, "Closed accounts cannot change state")
    account.status = payload.status
    db.commit()
    db.refresh(account)
    record_audit(
        db, user_id=user.id, action=f"account.{payload.status.value}",
        entity_type="account", entity_id=account.id,
        ip_address=request.client.host if request.client else None,
    )
    return account
