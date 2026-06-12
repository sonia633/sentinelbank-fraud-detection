"""Real-time fraud scoring service.

Loads a serialized scikit-learn / XGBoost model produced by the ML pipeline
(``ml/src/train.py``). If no model artifact is available it degrades gracefully
to a transparent rule-based heuristic so the platform remains fully functional
without the Kaggle dataset present.
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass

from app.core.config import settings
from app.models.enums import RiskLevel

logger = logging.getLogger(__name__)


@dataclass
class FraudResult:
    fraud_probability: float
    risk_score: float
    risk_level: RiskLevel
    is_fraud: bool
    model_name: str
    model_version: str
    explanation: str


class FraudDetectionService:
    """Singleton-style service wrapping the ML model lifecycle."""

    def __init__(self) -> None:
        self._model = None
        self._metadata: dict = {}
        self._feature_order: list[str] = []
        self._load_model()

    # ------------------------------------------------------------------ #
    # Model loading
    # ------------------------------------------------------------------ #
    def _load_model(self) -> None:
        model_path = os.path.join(settings.MODEL_DIR, "fraud_model.joblib")
        meta_path = os.path.join(settings.MODEL_DIR, "model_metadata.json")
        try:
            import joblib  # local import so the app starts even if absent

            if os.path.exists(model_path):
                self._model = joblib.load(model_path)
                if os.path.exists(meta_path):
                    with open(meta_path, encoding="utf-8") as fh:
                        self._metadata = json.load(fh)
                self._feature_order = self._metadata.get("feature_order", [])
                logger.info(
                    "Loaded fraud model '%s' v%s",
                    self._metadata.get("model_name", "unknown"),
                    self._metadata.get("version", "0"),
                )
                return
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Could not load ML model (%s); using heuristic fallback", exc)
        self._model = None

    @property
    def model_name(self) -> str:
        return self._metadata.get("model_name", "heuristic-rules") if not self._model \
            else self._metadata.get("model_name", "ml-model")

    @property
    def model_version(self) -> str:
        return self._metadata.get("version", "0.0-fallback")

    # ------------------------------------------------------------------ #
    # Scoring
    # ------------------------------------------------------------------ #
    def score(self, features: dict[str, float]) -> FraudResult:
        if self._model is not None and self._feature_order:
            probability = self._score_with_model(features)
            model_name = self._metadata.get("model_name", "ml-model")
        else:
            probability = self._score_with_heuristic(features)
            model_name = "heuristic-rules"

        risk_level = self._risk_level(probability)
        risk_score = round(probability * 100, 2)
        is_fraud = probability >= settings.FRAUD_THRESHOLD_HIGH
        explanation = self._explain(features, probability, risk_level)

        return FraudResult(
            fraud_probability=round(probability, 4),
            risk_score=risk_score,
            risk_level=risk_level,
            is_fraud=is_fraud,
            model_name=model_name,
            model_version=self.model_version,
            explanation=explanation,
        )

    def _score_with_model(self, features: dict[str, float]) -> float:
        import numpy as np

        vector = np.array([[features.get(f, 0.0) for f in self._feature_order]])
        try:
            proba = float(self._model.predict_proba(vector)[0][1])
        except Exception:  # pragma: no cover
            proba = float(self._model.predict(vector)[0])
        return max(0.0, min(1.0, proba))

    @staticmethod
    def _score_with_heuristic(features: dict[str, float]) -> float:
        """Transparent rule-based risk approximation (no dataset required)."""
        score = 0.02
        amount = features.get("amount", 0.0)
        if amount > 10_000:
            score += 0.45
        elif amount > 5_000:
            score += 0.30
        elif amount > 1_000:
            score += 0.12

        if features.get("is_foreign_country", 0):
            score += 0.18
        if features.get("is_night", 0):
            score += 0.10
        if features.get("is_new_device", 0):
            score += 0.15
        if features.get("velocity_1h", 0) > 5:
            score += 0.20
        if features.get("amount_to_balance_ratio", 0) > 0.8:
            score += 0.15

        return max(0.0, min(1.0, score))

    @staticmethod
    def _risk_level(probability: float) -> RiskLevel:
        if probability >= settings.FRAUD_THRESHOLD_CRITICAL:
            return RiskLevel.CRITICAL
        if probability >= settings.FRAUD_THRESHOLD_HIGH:
            return RiskLevel.HIGH
        if probability >= settings.FRAUD_THRESHOLD_MEDIUM:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    @staticmethod
    def _explain(features: dict[str, float], probability: float, level: RiskLevel) -> str:
        reasons: list[str] = []
        if features.get("amount", 0) > 5_000:
            reasons.append(f"high transaction amount (${features['amount']:,.2f})")
        if features.get("is_foreign_country", 0):
            reasons.append("transaction from a foreign country")
        if features.get("is_night", 0):
            reasons.append("transaction at unusual hour")
        if features.get("is_new_device", 0):
            reasons.append("unrecognized device")
        if features.get("velocity_1h", 0) > 5:
            reasons.append("high transaction velocity in the last hour")
        if features.get("amount_to_balance_ratio", 0) > 0.8:
            reasons.append("amount is a large fraction of the account balance")
        reason_text = "; ".join(reasons) if reasons else "no individual risk drivers exceeded thresholds"
        return (
            f"Risk classified as {level.value.upper()} "
            f"(probability {probability:.1%}). Key drivers: {reason_text}."
        )


# Module-level singleton
fraud_service = FraudDetectionService()
