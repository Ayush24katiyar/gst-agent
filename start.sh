#!/bin/sh
set -e

# Render sets PORT at runtime; migrations must run before the API accepts traffic.
alembic upgrade head
exec uvicorn apps.api.main:app --host 0.0.0.0 --port "$PORT"
