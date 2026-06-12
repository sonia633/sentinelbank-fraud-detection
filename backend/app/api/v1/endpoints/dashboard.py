"""Executive dashboard and analytics endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.dashboard import DashboardCharts, DashboardStats
from app.services import analytics_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

_VIEW = require_roles(
    UserRole.ADMINISTRATOR, UserRole.FRAUD_ANALYST, UserRole.BANK_EMPLOYEE, UserRole.AUDITOR
)


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    return analytics_service.get_stats(db)


@router.get("/charts", response_model=DashboardCharts)
def dashboard_charts(db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    return analytics_service.get_charts(db)
