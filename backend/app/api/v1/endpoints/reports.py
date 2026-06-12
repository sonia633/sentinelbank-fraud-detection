"""Reporting endpoints — PDF and Excel exports."""
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports"])

_VIEW = require_roles(
    UserRole.ADMINISTRATOR, UserRole.FRAUD_ANALYST, UserRole.AUDITOR
)


@router.get("/excel")
def export_excel(db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    content = report_service.generate_excel_report(db)
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=fraud_report.xlsx"},
    )


@router.get("/pdf")
def export_pdf(db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    content = report_service.generate_pdf_report(db)
    return StreamingResponse(
        iter([content]),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=fraud_report.pdf"},
    )
