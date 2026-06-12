# Architecture

SentinelBank follows **Clean Architecture** principles: dependencies point
inward, business logic is isolated from frameworks, and each layer has a single
responsibility.

## Layers

```
HTTP request
   │
   ▼
┌─────────────────────────────────────────────┐
│ API / Controllers   app/api/v1/endpoints     │  validation, auth, HTTP status
├─────────────────────────────────────────────┤
│ Services            app/services             │  business rules, orchestration
├─────────────────────────────────────────────┤
│ Models (ORM)        app/models               │  SQLAlchemy entities
│ Schemas (DTO)       app/schemas              │  Pydantic request/response
├─────────────────────────────────────────────┤
│ Core                app/core                 │  config, db, security, middleware
└─────────────────────────────────────────────┘
   │
   ▼
PostgreSQL · Redis · ML model (joblib)
```

### Responsibilities

| Layer | Folder | Responsibility |
| --- | --- | --- |
| Controllers | `app/api/v1/endpoints` | Translate HTTP ↔ domain, enforce auth/RBAC, return DTOs |
| Services | `app/services` | Business logic: fraud scoring, transaction processing, analytics, reports, audit |
| Models | `app/models` | SQLAlchemy ORM + relationships + enums |
| Schemas | `app/schemas` | Pydantic validation & serialization boundaries |
| Core | `app/core` | Settings, DB engine/session, JWT/hashing, middleware |
| Utils | `app/utils` | Pure helpers (identifier generation) |

## Real-time fraud flow

```
POST /transactions
   │
   ▼
transaction_service.create_transaction
   ├─ guard: account exists & ACTIVE
   ├─ compute velocity (last 1h) + known-device check
   ├─ features.build_features  ──────────────┐
   ├─ fraud_service.score  ◀── ML model ──────┘  → probability / risk level / explanation
   ├─ persist Transaction + FraudPrediction
   ├─ update account balance
   └─ if HIGH/CRITICAL: create Alert + open Investigation
   ▼
audit_service.record_audit
```

## ML engine

`FraudDetectionService` loads `fraud_model.joblib` + `model_metadata.json` from
`MODEL_DIR`. The metadata pins the **feature order** so inference matches
training. If no artifact is present, a transparent **rule-based fallback** keeps
the platform operational. Inference features are produced by
`app/services/features.py`, which mirrors `ml/src/features.py`.

## Cross-cutting concerns

- **Security middleware** — security headers + sliding-window rate limiter.
- **RBAC** — `require_roles(...)` dependency factory; superusers bypass.
- **Audit** — every sensitive mutation writes an immutable `audit_logs` row.
- **Config** — 12-factor: all settings from environment variables.

## Technology choices

| Concern | Choice | Why |
| --- | --- | --- |
| API | FastAPI | Async, OpenAPI/Swagger out of the box, Pydantic v2 |
| ORM | SQLAlchemy 2.0 | Typed `Mapped[...]`, mature, safe parameterization |
| Migrations | Alembic | Versioned schema evolution |
| ML | scikit-learn + XGBoost | Industry standard for tabular fraud |
| Frontend | React + TS + Tailwind + Chart.js | Fast SPA, typed, composable charts |
| Infra | Docker Compose | One-command reproducible stack |
