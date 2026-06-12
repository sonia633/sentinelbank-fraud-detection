"""Alert and investigation schemas."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import AlertStatus, InvestigationStatus, RiskLevel


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_id: int
    level: RiskLevel
    status: AlertStatus
    title: str
    description: str | None = None
    assigned_to: int | None = None
    created_at: datetime


class AlertAssign(BaseModel):
    assigned_to: int


class AlertStatusUpdate(BaseModel):
    status: AlertStatus


class InvestigationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_id: int
    status: InvestigationStatus
    analyst_id: int | None = None
    notes: str | None = None
    resolution: str | None = None
    opened_at: datetime
    resolved_at: datetime | None = None


class InvestigationUpdate(BaseModel):
    status: InvestigationStatus | None = None
    notes: str | None = None
    resolution: str | None = None


class InvestigationNote(BaseModel):
    note: str
