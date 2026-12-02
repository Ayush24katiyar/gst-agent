#!/bin/sh
set -e

# Stateless compute service: no database, no migrations. Render sets PORT.
exec uvicorn apps.api.main:app --host 0.0.0.0 --port "${PORT:-8000}"
