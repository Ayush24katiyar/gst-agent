"""FastAPI app factory.

Authentication is intentionally deferred: no login yet. The API runs in single-tenant
mode using LOCAL_FIRM_ID, and every query still filters on firm_id. See apps/api/README.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.db import LOCAL_FIRM_ID, Base, SessionLocal, engine
from apps.api.models import Firm
from apps.api.routers import (
    claims,
    clients,
    dashboard,
    ims,
    items,
    matching,
    periods,
    rule37a,
    uploads,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.get(Firm, LOCAL_FIRM_ID) is None:
            db.add(Firm(id=LOCAL_FIRM_ID, name="Local (single tenant)"))
            db.commit()
    yield


app = FastAPI(title="GST ITC Resolution Workspace", lifespan=lifespan)

# The Vite dev server runs on :5173; allow it so the UI can call the API directly
# as well as through the Vite proxy.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    # Production Vercel deployments (the UI also reaches the API through a
    # same-origin rewrite, so this is defence in depth for direct calls).
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


for router in (
    clients.router,
    uploads.router,
    matching.router,
    items.router,
    claims.router,
    periods.router,
    dashboard.router,
    ims.router,
    rule37a.router,
):
    app.include_router(router)
