# API Reference

Base URL: `http://localhost:8000/api/v1`
Interactive docs: **Swagger UI** `/docs` · **ReDoc** `/redoc` · OpenAPI JSON `/api/v1/openapi.json`

All endpoints except `/auth/register` and `/auth/login` require a Bearer token:

```
Authorization: Bearer <access_token>
```

## Authentication

| Method | Path | Roles | Description |
| --- | --- | --- | --- |
| POST | `/auth/register` | public | Create a user with a role |
| POST | `/auth/login` | public | OAuth2 password flow → access + refresh tokens |
| POST | `/auth/refresh` | public | Exchange a refresh token for new tokens |
| GET | `/auth/me` | any | Current user profile |

```bash
# Login (form-encoded)
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=admin@sentinelbank.com&password=Admin@12345"

# Authenticated request
curl http://localhost:8000/api/v1/dashboard/stats \
  -H "Authorization: Bearer $TOKEN"
```

## Customers

| Method | Path | Roles |
| --- | --- | --- |
| GET | `/customers` | Admin, Employee, Analyst, Auditor |
| POST | `/customers` | Admin, Employee |
| GET | `/customers/{id}` | viewers |
| PUT | `/customers/{id}` | Admin, Employee |
| DELETE | `/customers/{id}` | Admin |

## Accounts

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| GET | `/accounts` | viewers | filter `?customer_id=` |
| POST | `/accounts` | Admin, Employee | |
| GET | `/accounts/{id}` | viewers | |
| PATCH | `/accounts/{id}/status` | Admin, Employee | activate / freeze / close |

## Transactions

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| POST | `/transactions` | Admin, Employee | **scored in real time**; returns embedded `prediction` |
| GET | `/transactions` | viewers | `?account_id=&flagged_only=&skip=&limit=` |
| GET | `/transactions/{id}` | viewers | |

Example response (`POST /transactions`):

```json
{
  "id": 42,
  "reference": "a1b2c3d4-...",
  "amount": 18000.00,
  "transaction_type": "transfer",
  "status": "flagged",
  "country": "RU",
  "prediction": {
    "fraud_probability": 0.91,
    "risk_score": 91.0,
    "risk_level": "critical",
    "is_fraud_predicted": true,
    "model_name": "xgboost",
    "model_version": "20260101.120000",
    "explanation": "Risk classified as CRITICAL (probability 91.0%). Key drivers: high transaction amount ($18,000.00); transaction from a foreign country; ..."
  }
}
```

## Alerts

| Method | Path | Roles |
| --- | --- | --- |
| GET | `/alerts` | Admin, Analyst, Auditor · `?status=&level=` |
| GET | `/alerts/{id}` | viewers |
| PATCH | `/alerts/{id}/assign` | Admin, Analyst |
| PATCH | `/alerts/{id}/status` | Admin, Analyst |

## Investigations

| Method | Path | Roles |
| --- | --- | --- |
| GET | `/investigations` | Admin, Analyst, Auditor |
| GET | `/investigations/{id}` | viewers |
| POST | `/investigations/{id}/assign` | Admin, Analyst |
| POST | `/investigations/{id}/notes` | Admin, Analyst |
| PUT | `/investigations/{id}` | Admin, Analyst — mark fraud/legitimate, close |

## Dashboard & Reports

| Method | Path | Roles |
| --- | --- | --- |
| GET | `/dashboard/stats` | viewers |
| GET | `/dashboard/charts` | viewers |
| GET | `/reports/excel` | Admin, Analyst, Auditor |
| GET | `/reports/pdf` | Admin, Analyst, Auditor |

## Audit

| Method | Path | Roles |
| --- | --- | --- |
| GET | `/audit-logs` | Admin, Auditor · `?action=&user_id=&skip=&limit=` |

## Status codes

| Code | Meaning |
| --- | --- |
| 200 / 201 / 204 | Success |
| 401 | Missing/invalid token |
| 403 | Authenticated but insufficient role |
| 404 | Resource not found |
| 409 | Conflict (duplicate, illegal state transition) |
| 429 | Rate limit exceeded |
