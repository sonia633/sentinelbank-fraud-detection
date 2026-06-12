"""Transaction and fraud prediction schemas."""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import RiskLevel, TransactionStatus, TransactionType


class TransactionCreate(BaseModel):
    account_id: int
    amount: Decimal = Field(gt=0)
    transaction_type: TransactionType
    currency: str = Field(default="USD", min_length=3, max_length=3)
    merchant: str | None = None
    merchant_category: str | None = None
    location: str | None = None
    country: str | None = Field(default=None, max_length=2)
    device_info: str | None = None
    ip_address: str | None = None
    counterparty_account: str | None = None


class FraudPredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fraud_probability: float
    risk_score: float
    risk_level: RiskLevel
    is_fraud_predicted: bool
    model_name: str
    model_version: str
    explanation: str | None = None


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reference: str
    amount: Decimal
    currency: str
    transaction_type: TransactionType
    status: TransactionStatus
    merchant: str | None = None
    location: str | None = None
    country: str | None = None
    account_id: int
    timestamp: datetime
    prediction: FraudPredictionOut | None = None
