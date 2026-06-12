# Database

PostgreSQL 16, normalized to 3NF. Schema is defined by the SQLAlchemy models in
`backend/app/models` and materialized by Alembic migration `0001_initial`.

## Entity-Relationship Diagram

```mermaid
erDiagram
    ROLES ||--o{ USERS : "has"
    USERS ||--o{ INVESTIGATIONS : "assigned"
    USERS ||--o{ AUDIT_LOGS : "performs"
    CUSTOMERS ||--o{ ACCOUNTS : "owns"
    ACCOUNTS ||--o{ TRANSACTIONS : "has"
    TRANSACTIONS ||--|| FRAUD_PREDICTIONS : "scored by"
    TRANSACTIONS ||--o| ALERTS : "may raise"
    ALERTS ||--|| INVESTIGATIONS : "opens"

    ROLES {
      int id PK
      string name UK
      string description
    }
    USERS {
      int id PK
      string email UK
      string full_name
      string hashed_password
      bool is_active
      bool is_superuser
      int role_id FK
      datetime last_login
    }
    CUSTOMERS {
      int id PK
      string full_name
      date date_of_birth
      string email UK
      string phone
      text address
      string national_id UK
      bool kyc_verified
    }
    ACCOUNTS {
      int id PK
      string account_number UK
      enum account_type
      enum status
      numeric balance
      string currency
      int customer_id FK
    }
    TRANSACTIONS {
      int id PK
      string reference UK
      numeric amount
      enum transaction_type
      enum status
      string merchant
      string location
      string country
      string device_info
      int account_id FK
      datetime timestamp
    }
    FRAUD_PREDICTIONS {
      int id PK
      int transaction_id FK,UK
      float fraud_probability
      float risk_score
      enum risk_level
      bool is_fraud_predicted
      string model_name
      string model_version
      text explanation
    }
    ALERTS {
      int id PK
      int transaction_id FK,UK
      enum level
      enum status
      string title
      int assigned_to FK
    }
    INVESTIGATIONS {
      int id PK
      int alert_id FK,UK
      enum status
      int analyst_id FK
      text notes
      text resolution
      datetime resolved_at
    }
    AUDIT_LOGS {
      int id PK
      int user_id FK
      string action
      string entity_type
      string entity_id
      text detail
      string ip_address
      datetime created_at
    }
```

## Tables

| Table | Purpose | Key relationships |
| --- | --- | --- |
| `roles` | RBAC roles | 1—N `users` |
| `users` | Platform operators | N—1 `roles`; 1—N `investigations`, `audit_logs` |
| `customers` | Bank customers + KYC | 1—N `accounts` |
| `accounts` | Bank accounts | N—1 `customers`; 1—N `transactions` |
| `transactions` | Money movements | N—1 `accounts`; 1—1 `fraud_predictions`; 1—0..1 `alerts` |
| `fraud_predictions` | ML scoring result | 1—1 `transactions` |
| `alerts` | Auto-raised fraud alerts | 1—1 `transactions`; 1—1 `investigations` |
| `investigations` | Analyst workflow | 1—1 `alerts`; N—1 `users` |
| `audit_logs` | Immutable action trail | N—1 `users` |

## Migrations

```bash
# inside backend/ (or the backend container)
alembic upgrade head                       # apply
alembic revision --autogenerate -m "msg"   # new migration after model changes
alembic downgrade -1                        # roll back one
```

The baseline migration creates all tables from the ORM metadata; subsequent
changes use autogenerate, which diffs against that baseline.

## Seed data

`python -m app.db.seed` (run automatically on container start) inserts roles,
four demo users, five customers with accounts, and ~120 scored transactions.
