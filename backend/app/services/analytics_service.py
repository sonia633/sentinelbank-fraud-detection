"""Aggregations powering the executive dashboard."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.alert import Alert
from app.models.customer import Customer
from app.models.enums import AlertStatus, InvestigationStatus, RiskLevel
from app.models.fraud_prediction import FraudPrediction
from app.models.investigation import Investigation
from app.models.transaction import Transaction
from app.schemas.dashboard import (
    DashboardCharts,
    DashboardStats,
    RiskDistribution,
    TimeSeriesPoint,
)


def get_stats(db: Session) -> DashboardStats:
    total_customers = db.scalar(select(func.count(Customer.id))) or 0
    total_accounts = db.scalar(select(func.count(Account.id))) or 0
    total_transactions = db.scalar(select(func.count(Transaction.id))) or 0
    fraudulent = db.scalar(
        select(func.count(FraudPrediction.id)).where(
            FraudPrediction.is_fraud_predicted.is_(True)
        )
    ) or 0
    exposure = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0))
        .join(FraudPrediction, FraudPrediction.transaction_id == Transaction.id)
        .where(FraudPrediction.is_fraud_predicted.is_(True))
    ) or 0
    open_alerts = db.scalar(
        select(func.count(Alert.id)).where(Alert.status != AlertStatus.RESOLVED)
    ) or 0
    open_investigations = db.scalar(
        select(func.count(Investigation.id)).where(
            Investigation.status.in_(
                [InvestigationStatus.OPEN, InvestigationStatus.IN_PROGRESS]
            )
        )
    ) or 0

    fraud_rate = (fraudulent / total_transactions * 100) if total_transactions else 0.0

    return DashboardStats(
        total_customers=total_customers,
        total_accounts=total_accounts,
        total_transactions=total_transactions,
        fraudulent_transactions=fraudulent,
        fraud_rate=round(fraud_rate, 2),
        total_financial_exposure=float(exposure),
        open_alerts=open_alerts,
        open_investigations=open_investigations,
    )


def get_charts(db: Session) -> DashboardCharts:
    # Risk distribution
    dist_rows = db.execute(
        select(FraudPrediction.risk_level, func.count(FraudPrediction.id)).group_by(
            FraudPrediction.risk_level
        )
    ).all()
    dist_map = {level: count for level, count in dist_rows}
    risk_distribution = RiskDistribution(
        low=dist_map.get(RiskLevel.LOW, 0),
        medium=dist_map.get(RiskLevel.MEDIUM, 0),
        high=dist_map.get(RiskLevel.HIGH, 0),
        critical=dist_map.get(RiskLevel.CRITICAL, 0),
    )

    # Daily fraud trend & volume (last 14 buckets by date)
    day = func.date(Transaction.timestamp)
    volume_rows = db.execute(
        select(day.label("d"), func.count(Transaction.id))
        .group_by("d")
        .order_by("d")
    ).all()
    transaction_volume = [
        TimeSeriesPoint(label=str(d), value=float(c)) for d, c in volume_rows[-14:]
    ]

    fraud_rows = db.execute(
        select(day.label("d"), func.count(FraudPrediction.id))
        .join(FraudPrediction, FraudPrediction.transaction_id == Transaction.id)
        .where(FraudPrediction.is_fraud_predicted.is_(True))
        .group_by("d")
        .order_by("d")
    ).all()
    fraud_trend = [TimeSeriesPoint(label=str(d), value=float(c)) for d, c in fraud_rows[-14:]]

    # Fraud by region (country)
    region_rows = db.execute(
        select(Transaction.country, func.count(FraudPrediction.id))
        .join(FraudPrediction, FraudPrediction.transaction_id == Transaction.id)
        .where(FraudPrediction.is_fraud_predicted.is_(True))
        .group_by(Transaction.country)
        .order_by(func.count(FraudPrediction.id).desc())
    ).all()
    fraud_by_region = [
        TimeSeriesPoint(label=country or "Unknown", value=float(c))
        for country, c in region_rows[:10]
    ]

    return DashboardCharts(
        fraud_trend=fraud_trend,
        transaction_volume=transaction_volume,
        risk_distribution=risk_distribution,
        fraud_by_region=fraud_by_region,
    )
