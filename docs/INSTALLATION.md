# Installation Guide

## Option A — Docker (recommended)

**Prerequisites:** Docker 24+ and Docker Compose v2.

```bash
git clone <repo-url> sentinelbank && cd sentinelbank
cp .env.example .env
# (optional) edit .env: set a strong SECRET_KEY and DB credentials
docker compose up -d --build
```

Verify:

```bash
curl http://localhost:8000/health        # {"status":"healthy", ...}
open http://localhost:3000                # frontend
open http://localhost:8000/docs           # Swagger UI
```

Stop / reset:

```bash
docker compose down          # stop
docker compose down -v       # stop + wipe database volume
```

### Train and deploy a real ML model (optional)

```bash
docker compose --profile train up trainer   # trains, writes to shared volume
docker compose restart backend              # backend picks up the model
```

---

## Option B — Local development

### Backend

**Prerequisites:** Python 3.12, a running PostgreSQL and Redis (or point at Docker ones).

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Configure DB connection (env or .env in backend/)
export POSTGRES_HOST=localhost
export POSTGRES_USER=fraud_admin
export POSTGRES_PASSWORD=fraud_secret
export POSTGRES_DB=fraud_db

alembic upgrade head               # create schema
python -m app.db.seed              # seed demo data
uvicorn app.main:app --reload      # http://localhost:8000
```

### Frontend

**Prerequisites:** Node 20+.

```bash
cd frontend
npm install
echo "VITE_API_BASE_URL=http://localhost:8000/api/v1" > .env.local
npm run dev                        # http://localhost:3000
```

### ML pipeline

```bash
cd ml
pip install -r requirements.txt
python src/train.py --out ../backend/ml_models      # synthetic, deployable model
# or, with the Kaggle dataset placed in ml/data/creditcard.csv:
python src/train_kaggle.py --data data/creditcard.csv
jupyter notebook notebooks/01_eda_and_training.ipynb
```

---

## Running tests

```bash
cd backend
pytest                              # uses an in-memory SQLite DB; no services needed
```

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `backend` restarts on boot | DB not ready yet — entrypoint waits up to 60s; check `docker compose logs db` |
| 401 on every call | token missing/expired — re-login via `/auth/login` |
| Frontend can't reach API | confirm `VITE_API_BASE_URL` and CORS origin in `.env` |
| `psycopg2` build error (local) | install `libpq-dev` / use the Docker path |
