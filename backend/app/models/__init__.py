"""ORM models package. Importing registers all models on the Base metadata."""
from app.models.account import Account
from app.models.alert import Alert
from app.models.audit_log import AuditLog
from app.models.customer import Customer
from app.models.fraud_prediction import FraudPrediction
from app.models.investigation import Investigation
from app.models.transaction import Transaction
from app.models.user import Role, User

__all__ = [
    "Account",
    "Alert",
    "AuditLog",
    "Customer",
    "FraudPrediction",
    "Investigation",
    "Transaction",
    "Role",
    "User",
]
