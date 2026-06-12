"""Transaction endpoints with real-time fraud scoring."""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.enums import UserRole
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import TransactionCreate, TransactionOut
from app.services import transaction_service
from app.services.audit_service import record_audit

router = APIRouter(prefix="/transactions", tags=["Transactions"])

_CREATE = require_roles(UserRole.ADMINISTRATOR, UserRole.BANK_EMPLOYEE)
_VIEW = require_roles(
    UserRole.ADMINISTRATOR, UserRole.BANK_EMPLOYEE, UserRole.FRAUD_ANALYST, UserRole.AUDITOR
)


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_CREATE),
):
    txn = transaction_service.create_transaction(db, payload)
    record_audit(
        db, user_id=user.id, action="transaction.create", entity_type="transaction",
        entity_id=txn.id,
        detail=f"risk={txn.prediction.risk_level.value} p={txn.prediction.fraud_probability}",
        ip_address=request.client.host if request.client else None,
    )
    return txn


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    account_id: int | None = None,
    flagged_only: bool = False,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(_VIEW),
):
    stmt = select(Transaction).options(selectinload(Transaction.prediction))
    if account_id is not None:
        stmt = stmt.where(Transaction.account_id == account_id)
    stmt = stmt.order_by(Transaction.timestamp.desc()).offset(skip).limit(limit)
    txns = db.scalars(stmt).all()
    if flagged_only:
        txns = [t for t in txns if t.prediction and t.prediction.is_fraud_predicted]
    return txns


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(transaction_id: int, db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return txn
