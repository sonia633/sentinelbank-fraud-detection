"""Fraud investigation workflow endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.enums import (
    AlertStatus,
    InvestigationStatus,
    TransactionStatus,
    UserRole,
)
from app.models.investigation import Investigation
from app.models.user import User
from app.schemas.alert import InvestigationNote, InvestigationOut, InvestigationUpdate
from app.services.audit_service import record_audit

router = APIRouter(prefix="/investigations", tags=["Investigations"])

_ANALYST = require_roles(UserRole.ADMINISTRATOR, UserRole.FRAUD_ANALYST)
_VIEW = require_roles(UserRole.ADMINISTRATOR, UserRole.FRAUD_ANALYST, UserRole.AUDITOR)

_RESOLVED = {InvestigationStatus.CONFIRMED_FRAUD, InvestigationStatus.LEGITIMATE, InvestigationStatus.CLOSED}


@router.get("", response_model=list[InvestigationOut])
def list_investigations(
    status_filter: InvestigationStatus | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(_VIEW),
):
    stmt = select(Investigation)
    if status_filter is not None:
        stmt = stmt.where(Investigation.status == status_filter)
    return db.scalars(stmt.order_by(Investigation.opened_at.desc())).all()


@router.get("/{investigation_id}", response_model=InvestigationOut)
def get_investigation(
    investigation_id: int, db: Session = Depends(get_db), _: User = Depends(_VIEW)
):
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Investigation not found")
    return inv


@router.post("/{investigation_id}/assign", response_model=InvestigationOut)
def assign_self(
    investigation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_ANALYST),
):
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Investigation not found")
    inv.analyst_id = user.id
    inv.status = InvestigationStatus.IN_PROGRESS
    db.commit()
    db.refresh(inv)
    record_audit(
        db, user_id=user.id, action="investigation.assign", entity_type="investigation",
        entity_id=inv.id, ip_address=request.client.host if request.client else None,
    )
    return inv


@router.post("/{investigation_id}/notes", response_model=InvestigationOut)
def add_note(
    investigation_id: int,
    payload: InvestigationNote,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_ANALYST),
):
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Investigation not found")
    stamp = datetime.now(timezone.utc).isoformat(timespec="minutes")
    line = f"[{stamp}] {user.full_name}: {payload.note}"
    inv.notes = f"{inv.notes}\n{line}" if inv.notes else line
    db.commit()
    db.refresh(inv)
    record_audit(
        db, user_id=user.id, action="investigation.note", entity_type="investigation",
        entity_id=inv.id, ip_address=request.client.host if request.client else None,
    )
    return inv


@router.put("/{investigation_id}", response_model=InvestigationOut)
def update_investigation(
    investigation_id: int,
    payload: InvestigationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_ANALYST),
):
    """Update status / resolution. Marking confirmed-fraud or legitimate closes
    the linked alert and updates the transaction status accordingly."""
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Investigation not found")

    data = payload.model_dump(exclude_unset=True)
    new_status = data.get("status")
    if "notes" in data:
        inv.notes = data["notes"]
    if "resolution" in data:
        inv.resolution = data["resolution"]

    if new_status is not None:
        inv.status = new_status
        if new_status in _RESOLVED:
            inv.resolved_at = datetime.now(timezone.utc)
            alert = inv.alert
            alert.status = AlertStatus.RESOLVED
            txn = alert.transaction
            if new_status == InvestigationStatus.CONFIRMED_FRAUD:
                txn.status = TransactionStatus.BLOCKED
            elif new_status == InvestigationStatus.LEGITIMATE:
                txn.status = TransactionStatus.COMPLETED

    db.commit()
    db.refresh(inv)
    record_audit(
        db, user_id=user.id, action="investigation.update", entity_type="investigation",
        entity_id=inv.id, detail=f"status={inv.status.value}",
        ip_address=request.client.host if request.client else None,
    )
    return inv
