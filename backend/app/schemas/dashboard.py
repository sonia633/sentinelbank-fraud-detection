"""Dashboard and analytics schemas."""
from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_customers: int
    total_accounts: int
    total_transactions: int
    fraudulent_transactions: int
    fraud_rate: float
    total_financial_exposure: float
    open_alerts: int
    open_investigations: int


class TimeSeriesPoint(BaseModel):
    label: str
    value: float


class RiskDistribution(BaseModel):
    low: int
    medium: int
    high: int
    critical: int


class DashboardCharts(BaseModel):
    fraud_trend: list[TimeSeriesPoint]
    transaction_volume: list[TimeSeriesPoint]
    risk_distribution: RiskDistribution
    fraud_by_region: list[TimeSeriesPoint]
