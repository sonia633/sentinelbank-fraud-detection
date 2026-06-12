"""Synthetic banking-transaction generator.

Produces a labelled dataset over the SAME engineered features the platform
computes at inference time, so the trained model is directly deployable for
real-time scoring. Used when the Kaggle dataset is unavailable.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from features import FEATURE_ORDER


def generate(n: int = 50_000, fraud_rate: float = 0.04, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n_fraud = int(n * fraud_rate)
    n_legit = n - n_fraud

    def legit_block(size: int) -> dict:
        amount = rng.gamma(shape=2.0, scale=120.0, size=size)
        hour = rng.integers(6, 23, size=size)
        balance = rng.gamma(shape=3.0, scale=4000.0, size=size) + 500
        return {
            "amount": amount,
            "hour": hour,
            "is_night": ((hour < 6) | (hour >= 23)).astype(float),
            "is_foreign_country": rng.binomial(1, 0.12, size).astype(float),
            "is_new_device": rng.binomial(1, 0.18, size).astype(float),
            "velocity_1h": rng.poisson(1.6, size).astype(float),
            "account_balance": balance,
            "amount_to_balance_ratio": np.minimum(amount / np.maximum(balance, 1), 5.0),
            "is_high_amount": (amount > 5000).astype(float),
            "is_fraud": np.zeros(size),
        }

    def fraud_block(size: int) -> dict:
        # Overlapping distributions (not linearly separable) so the task is
        # realistic — tree models can exploit interactions a linear model can't.
        amount = rng.gamma(shape=2.2, scale=900.0, size=size) + 300
        hour = rng.choice(np.arange(0, 24), size=size, p=_night_heavy())
        balance = rng.gamma(shape=2.5, scale=3500.0, size=size) + 300
        return {
            "amount": amount,
            "hour": hour,
            "is_night": ((hour < 6) | (hour >= 23)).astype(float),
            "is_foreign_country": rng.binomial(1, 0.42, size).astype(float),
            "is_new_device": rng.binomial(1, 0.45, size).astype(float),
            "velocity_1h": rng.poisson(3.2, size).astype(float),
            "account_balance": balance,
            "amount_to_balance_ratio": np.minimum(amount / np.maximum(balance, 1), 5.0),
            "is_high_amount": (amount > 5000).astype(float),
            "is_fraud": np.ones(size),
        }

    df = pd.concat(
        [pd.DataFrame(legit_block(n_legit)), pd.DataFrame(fraud_block(n_fraud))],
        ignore_index=True,
    ).sample(frac=1.0, random_state=seed).reset_index(drop=True)

    # Inject ~3% label noise so no model reaches a perfect score (realistic).
    flip = rng.random(len(df)) < 0.03
    df.loc[flip, "is_fraud"] = 1.0 - df.loc[flip, "is_fraud"]

    return df[FEATURE_ORDER + ["is_fraud"]]


def _night_heavy() -> np.ndarray:
    weights = np.ones(24)
    weights[0:6] = 4.0
    weights[23] = 4.0
    return weights / weights.sum()
