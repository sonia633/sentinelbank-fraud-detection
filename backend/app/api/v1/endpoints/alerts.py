"""Fraud alert endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.alert import Alert
from app.models.enums import AlertStatus, RiskLevel, UserRole
from app.models.user import User
from app.schemas.alert import AlertAssign, AlertOut, AlertStatusUpdate
from app.services.audit_service import record_audit

router = APIRouter(prefix="/alerts", tags=["Alerts"])

_ANALYST = require_roles(UserRole.ADMINISTRATOR, UserRole.FRAUD_ANALYST)
_VIEW = require_roles(
    UserRole.ADMINISTRATOR, UserRole.FRAUD_ANALYST, UserRole.AUDITOR
)


@router.get("", response_model=list[AlertOut])
def list_alerts(
    status_filter: AlertStatus | None = Query(default=None, alias="status"),
    level: RiskLevel | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(_VIEW),
):
    stmt = select(Alert)
    if status_filter is not None:
        stmt = stmt.where(Alert.status == status_filter)
    if level is not None:
        stmt = stmt.where(Alert.level == level)
    stmt = stmt.order_by(Alert.created_at.desc()).offset(skip).limit(limit)
    return db.scalars(stmt).all()


@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(alert_id: int, db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    return alert


@router.patch("/{alert_id}/assign", response_model=AlertOut)
def assign_alert(
    alert_id: int,
    payload: AlertAssign,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_ANALYST),
):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    alert.assigned_to = payload.assigned_to
    alert.status = AlertStatus.ASSIGNED
    db.commit()
    db.refresh(alert)
    record_audit(
        db, user_id=user.id, action="alert.assign", entity_type="alert",
        entity_id=alert.id, detail=f"assigned_to={payload.assigned_to}",
        ip_address=request.client.host if request.client else None,
    )
    return alert


@router.patch("/{alert_id}/status", response_model=AlertOut)
def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_ANALYST),
):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    alert.status = payload.status
    db.commit()
    db.refresh(alert)
    record_audit(
        db, user_id=user.id, action="alert.status", entity_type="alert",
        entity_id=alert.id, detail=f"status={payload.status.value}",
        ip_address=request.client.host if request.client else None,
    )
    return alert
