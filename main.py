"""Entry point for the FastAPI CLI.

    uv run fastapi dev          # auto-reload, http://127.0.0.1:8000
    uv run fastapi run          # production mode
    uv run uvicorn main:app     # plain uvicorn also works
"""

from apps.api.main import app

__all__ = ["app"]
