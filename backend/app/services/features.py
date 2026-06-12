"""Feature engineering for real-time inference.

Mirrors the offline feature pipeline in ``ml/src/features.py`` so that the
features fed to the model at inference time match training.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.models.account import Account
from app.models.transaction import Transaction


def build_features(
    *,
    amount: float,
    account: Account,
    country: str | None,
    device_info: str | None,
    timestamp: datetime,
    velocity_1h: int,
    known_device: bool,
) -> dict[str, float]:
    """Construct the feature vector for a single transaction."""
    hour = timestamp.astimezone(timezone.utc).hour
    balance = float(account.balance or 0)
    home_country = "US"  # simplification: bank's home country

    ratio = float(amount) / balance if balance > 0 else 1.0

    return {
        "amount": float(amount),
        "hour": float(hour),
        "is_night": 1.0 if hour < 6 or hour >= 23 else 0.0,
        "is_foreign_country": 1.0 if country and country.upper() != home_country else 0.0,
        "is_new_device": 0.0 if known_device else 1.0,
        "velocity_1h": float(velocity_1h),
        "account_balance": balance,
        "amount_to_balance_ratio": min(ratio, 5.0),
        "is_high_amount": 1.0 if amount > 5_000 else 0.0,
    }


FEATURE_NAMES = [
    "amount",
    "hour",
    "is_night",
    "is_foreign_country",
    "is_new_device",
    "velocity_1h",
    "account_balance",
    "amount_to_balance_ratio",
    "is_high_amount",
]
