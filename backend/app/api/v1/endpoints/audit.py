"""Audit log viewing endpoints (Administrators and Auditors only)."""
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.audit_log import AuditLog
from app.models.enums import UserRole
from app.models.user import User

router = APIRouter(prefix="/audit-logs", tags=["Audit"])

_VIEW = require_roles(UserRole.ADMINISTRATOR, UserRole.AUDITOR)


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    action: str
    entity_type: str | None
    entity_id: str | None
    detail: str | None
    ip_address: str | None
    created_at: datetime


@router.get("", response_model=list[AuditLogOut])
def list_audit_logs(
    action: str | None = None,
    user_id: int | None = None,
    skip: int = 0,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(_VIEW),
):
    stmt = select(AuditLog)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if user_id is not None:
        stmt = stmt.where(AuditLog.user_id == user_id)
    stmt = stmt.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit)
    return db.scalars(stmt).all()
