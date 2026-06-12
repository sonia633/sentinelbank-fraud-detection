#!/usr/bin/env bash
set -e

echo "⏳ Waiting for PostgreSQL at ${POSTGRES_HOST}:${POSTGRES_PORT}..."
python - <<'PY'
import os, time, socket
host = os.getenv("POSTGRES_HOST", "db")
port = int(os.getenv("POSTGRES_PORT", "5432"))
for _ in range(60):
    try:
        with socket.create_connection((host, port), timeout=2):
            break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("PostgreSQL not reachable")
print("✅ PostgreSQL is up")
PY

echo "📦 Running Alembic migrations..."
alembic upgrade head || echo "⚠️  Alembic migration skipped/failed; creating tables from metadata."

echo "🌱 Seeding database..."
python -m app.db.seed || echo "⚠️  Seeding skipped."

echo "🚀 Starting API server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
