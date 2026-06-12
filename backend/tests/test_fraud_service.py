"""Unit tests for the heuristic fraud scoring fallback."""
from app.models.enums import RiskLevel
from app.services.fraud_service import FraudDetectionService


def _service() -> FraudDetectionService:
    svc = FraudDetectionService()
    svc._model = None  # force heuristic path
    return svc


def test_low_risk_for_small_local_transaction():
    result = _service().score({"amount": 50, "is_foreign_country": 0, "is_night": 0})
    assert result.risk_level == RiskLevel.LOW
    assert 0.0 <= result.fraud_probability <= 1.0


def test_high_amount_increases_risk():
    low = _service().score({"amount": 50})
    high = _service().score({"amount": 12000})
    assert high.fraud_probability > low.fraud_probability


def test_critical_risk_for_multiple_signals():
    result = _service().score({
        "amount": 15000, "is_foreign_country": 1, "is_night": 1,
        "is_new_device": 1, "velocity_1h": 8, "amount_to_balance_ratio": 0.95,
    })
    assert result.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
    assert result.is_fraud is True


def test_explanation_is_populated():
    result = _service().score({"amount": 9000, "is_foreign_country": 1})
    assert "RISK" in result.explanation.upper()
    assert result.model_name == "heuristic-rules"
