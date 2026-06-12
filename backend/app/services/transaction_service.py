"""Transaction processing orchestration.

Creates a transaction, scores it for fraud in real time, persists the
prediction, and automatically raises an alert + opens an investigation when
the risk is High or Critical.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.alert import Alert
from app.models.enums import (
    AccountStatus,
    InvestigationStatus,
    RiskLevel,
    TransactionStatus,
    TransactionType,
)
from app.models.fraud_prediction import FraudPrediction
from app.models.investigation import Investigation
from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate
from app.services.features import build_features
from app.services.fraud_service import fraud_service

_ALERTING_LEVELS = {RiskLevel.HIGH, RiskLevel.CRITICAL}


def _transaction_velocity(db: Session, account_id: int, now: datetime) -> int:
    window_start = now - timedelta(hours=1)
    stmt = select(func.count(Transaction.id)).where(
        Transaction.account_id == account_id,
        Transaction.timestamp >= window_start,
    )
    return int(db.scalar(stmt) or 0)


def _known_device(db: Session, account_id: int, device_info: str | None) -> bool:
    if not device_info:
        return False
    stmt = select(Transaction.id).where(
        Transaction.account_id == account_id,
        Transaction.device_info == device_info,
    ).limit(1)
    return db.scalar(stmt) is not None


def create_transaction(db: Session, payload: TransactionCreate) -> Transaction:
    account = db.get(Account, payload.account_id)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found")
    if account.status != AccountStatus.ACTIVE:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Account is {account.status.value}; transactions are not permitted",
        )

    now = datetime.now(timezone.utc)
    velocity = _transaction_velocity(db, account.id, now)
    known_device = _known_device(db, account.id, payload.device_info)

    features = build_features(
        amount=float(payload.amount),
        account=account,
        country=payload.country,
        device_info=payload.device_info,
        timestamp=now,
        velocity_1h=velocity,
        known_device=known_device,
    )
    result = fraud_service.score(features)

    txn = Transaction(
        reference=str(uuid.uuid4()),
        amount=payload.amount,
        currency=payload.currency,
        transaction_type=payload.transaction_type,
        merchant=payload.merchant,
        merchant_category=payload.merchant_category,
        location=payload.location,
        country=payload.country,
        device_info=payload.device_info,
        ip_address=payload.ip_address,
        counterparty_account=payload.counterparty_account,
        account_id=account.id,
        timestamp=now,
        status=TransactionStatus.FLAGGED
        if result.risk_level in _ALERTING_LEVELS
        else TransactionStatus.COMPLETED,
    )
    db.add(txn)
    db.flush()  # assign txn.id

    prediction = FraudPrediction(
        transaction_id=txn.id,
        fraud_probability=result.fraud_probability,
        risk_score=result.risk_score,
        risk_level=result.risk_level,
        is_fraud_predicted=result.is_fraud,
        model_name=result.model_name,
        model_version=result.model_version,
        explanation=result.explanation,
    )
    db.add(prediction)

    # Apply balance changes only when the transaction is not blocked.
    if txn.status != TransactionStatus.BLOCKED:
        _apply_balance(account, payload.transaction_type, payload.amount)

    if result.risk_level in _ALERTING_LEVELS:
        _raise_alert(db, txn, result.risk_level)

    db.commit()
    db.refresh(txn)
    return txn


def _apply_balance(account: Account, ttype: TransactionType, amount: Decimal) -> None:
    if ttype in (TransactionType.DEPOSIT,):
        account.balance = (account.balance or Decimal("0")) + amount
    else:
        account.balance = (account.balance or Decimal("0")) - amount


def _raise_alert(db: Session, txn: Transaction, level: RiskLevel) -> None:
    alert = Alert(
        transaction_id=txn.id,
        level=level,
        title=f"{level.value.capitalize()}-risk transaction {txn.reference[:8]}",
        description=txn.prediction.explanation if txn.prediction else None,
    )
    db.add(alert)
    db.flush()
    investigation = Investigation(
        alert_id=alert.id,
        status=InvestigationStatus.OPEN,
    )
    db.add(investigation)
