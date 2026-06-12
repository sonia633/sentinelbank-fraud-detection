"""Account schemas."""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AccountStatus, AccountType


class AccountCreate(BaseModel):
    customer_id: int
    account_type: AccountType = AccountType.CURRENT
    currency: str = Field(default="USD", min_length=3, max_length=3)
    initial_deposit: Decimal = Field(default=Decimal("0"), ge=0)


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_number: str
    account_type: AccountType
    status: AccountStatus
    balance: Decimal
    currency: str
    customer_id: int
    created_at: datetime


class AccountStatusUpdate(BaseModel):
    status: AccountStatus
