#!/bin/sh
set -eu

echo "Ejecutando migraciones..."
alembic upgrade head

echo "Migraciones ejecutadas. Iniciando API..."

exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8080}" \
    --proxy-headers \
    --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-*}"
