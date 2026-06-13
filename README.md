# 🛡️ SentinelBank — AI Banking Fraud Detection Platform

<!-- live-demo -->
## 🌐 Démo en ligne

👉 **[Voir le site en ligne](https://sonia633.github.io/sentinelbank-fraud-detection/)**

<!-- run-site -->
## ▶️ Voir le site (en local)

```bash
cd frontend && npm install && npm run dev
# Backend : cd backend && uvicorn app.main:app
```

Puis ouvrir dans le navigateur : **http://localhost:3000**

> Login : admin@sentinelbank.com / Admin@12345

<!-- doc-pdf -->
## 📄 Explication du code

📥 **[Télécharger le PDF d'explication du code](EXPLICATION-CODE.pdf)** — architecture, fichiers principaux, API et démarrage, expliqués pas à pas.

An enterprise-grade, production-style platform that a modern bank could use to
**monitor, analyze, and prevent fraudulent transactions in real time** — combining
core banking operations with a machine-learning fraud engine, an investigation
workflow, executive analytics, and full audit/compliance logging.

[![CI](https://github.com/your-org/sentinelbank/actions/workflows/ci.yml/badge.svg)](./.github/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![React](https://img.shields.io/badge/React-18-61dafb)
![License](https://img.shields.io/badge/license-MIT-green)

---

## ✨ Features

| Domain | Capabilities |
| --- | --- |
| **Authentication** | Registration, JWT access + refresh tokens, bcrypt password hashing, RBAC (Administrator / Fraud Analyst / Bank Employee / Auditor) |
| **Customers** | CRUD + KYC fields, uniqueness validation |
| **Accounts** | Savings / Current / Business; activate, freeze, close |
| **Transactions** | Deposits, withdrawals, transfers, card payments with merchant / location / device metadata |
| **Real-time fraud detection** | Every transaction is scored by an ML model (XGBoost / RandomForest / LogReg) → probability, risk score, risk level, human-readable explanation |
| **Alerts** | Auto-generated for High/Critical risk; assignment & status workflow |
| **Investigations** | Analyst notes, mark fraud/legitimate, resolution tracking |
| **Dashboard** | Executive KPIs + Chart.js visualizations (fraud trend, volume, risk distribution, fraud by region) |
| **Reporting** | PDF & Excel exports |
| **Audit & Compliance** | Immutable audit log of every sensitive action |
| **Security** | Input validation, rate limiting, security headers (XSS/clickjacking/MIME), CORS, parameterized queries (no SQL injection), secrets via env |

---

## 🏗️ Architecture

```
┌──────────────┐     ┌────────────────────────────────────────┐     ┌────────────┐
│  React + TS  │ ──▶ │  FastAPI  (Clean Architecture)         │ ──▶ │ PostgreSQL │
│  Tailwind    │     │  endpoints → services → repositories   │     └────────────┘
│  Chart.js    │     │  + ML fraud engine (joblib model)      │ ──▶ │   Redis    │
└──────────────┘     └────────────────────────────────────────┘     └────────────┘
```

Layered backend: **Controllers (endpoints) → Services → Models/Repositories → Schemas → Utilities**.
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DATABASE.md](docs/DATABASE.md).

---

## 🚀 Quick start (Docker)

```bash
git clone <repo-url> sentinelbank && cd sentinelbank
cp .env.example .env          # adjust secrets for production
docker compose up -d --build
```

| Service | URL |
| --- | --- |
| Frontend | http://localhost:3000 |
| API (Swagger UI) | http://localhost:8000/docs |
| API (ReDoc) | http://localhost:8000/redoc |
| Health | http://localhost:8000/health |

The backend auto-runs migrations and **seeds demo data** (customers, accounts,
and ~120 scored transactions including fraudulent ones).

**Demo logins**

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `admin@sentinelbank.com` | `Admin@12345` |
| Fraud Analyst | `analyst@sentinelbank.com` | `Analyst@123` |
| Bank Employee | `employee@sentinelbank.com` | `Employee@12` |
| Auditor | `auditor@sentinelbank.com` | `Auditor@123` |

> Out of the box the fraud engine uses a transparent **rule-based fallback** so the
> platform is fully functional with zero ML setup. To train and deploy a real model:
>
> ```bash
> docker compose --profile train up trainer    # writes model into shared volume
> docker compose restart backend
> ```

---

## 🤖 Machine Learning

A complete pipeline (see [ml/](ml/)):

- **Data** — Kaggle Credit Card Fraud dataset (`ml/data/creditcard.csv`) *or* a
  synthetic banking-feature generator (no download required).
- **Workflow** — cleaning, EDA, feature engineering, **SMOTE** balancing,
  training **Logistic Regression / Random Forest / XGBoost**, and model
  comparison on **Precision / Recall / F1 / ROC-AUC**.
- **Best model** selected by ROC-AUC, saved with `joblib` + JSON metadata
  (**model versioning** via UTC timestamp).
- **Notebook** — [ml/notebooks/01_eda_and_training.ipynb](ml/notebooks/01_eda_and_training.ipynb).

```bash
# Local training (synthetic features used by the live API)
cd ml && pip install -r requirements.txt
python src/train.py --out ../backend/ml_models

# Kaggle benchmark pipeline
python src/train_kaggle.py --data data/creditcard.csv
```

---

## 🧪 Testing

```bash
cd backend
pip install -r requirements.txt
pytest                      # unit + integration + API tests, coverage report
```

Coverage target: **> 80%** (enforced in CI via `--cov-fail-under=80`).

---

## 📚 Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Database & ER Diagram](docs/DATABASE.md)

---

## 🗂️ Project structure

```
fraud-detection/
├── backend/      FastAPI app (endpoints, services, models, schemas, utils)
│   ├── app/
│   ├── alembic/  migrations
│   └── tests/    pytest suite
├── frontend/     React + TS + Tailwind + Chart.js SPA
├── ml/           training pipeline, synthetic data, notebooks
├── docs/         architecture, API, database docs
├── .github/      CI/CD workflows
└── docker-compose.yml
```

---

## 🔐 Security notes

- Change `SECRET_KEY` and all default passwords before any non-local use.
- JWTs are signed (HS256); refresh tokens are separated by `type` claim.
- Rate limiting, security headers, and CORS are enabled by default.
- All DB access uses SQLAlchemy parameterized queries.

## 📄 License

MIT — for educational / portfolio use.
