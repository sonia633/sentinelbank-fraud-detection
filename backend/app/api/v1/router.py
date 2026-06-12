"""Aggregate all v1 endpoint routers."""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    accounts,
    alerts,
    audit,
    auth,
    customers,
    dashboard,
    investigations,
    reports,
    transactions,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(customers.router)
api_router.include_router(accounts.router)
api_router.include_router(transactions.router)
api_router.include_router(alerts.router)
api_router.include_router(investigations.router)
api_router.include_router(dashboard.router)
api_router.include_router(reports.router)
api_router.include_router(audit.router)
