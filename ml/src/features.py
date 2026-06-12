"""Canonical feature definition shared by training and (mirrored in) the API.

The backend replicates this list in ``backend/app/services/features.py``. Keep
the two in sync: the model is trained on exactly these columns in this order.
"""

FEATURE_ORDER = [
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
