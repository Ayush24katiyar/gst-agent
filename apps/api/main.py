"""FastAPI app factory.

Authentication is intentionally deferred: no login yet. The API runs in single-tenant
mode using LOCAL_FIRM_ID, and every query still filters on firm_id. See apps/api/README.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from apps.api.db import LOCAL_FIRM_ID, Base, SessionLocal, engine
from apps.api.models import Firm
from apps.api.routers import claims, clients, items, matching, uploads


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.get(Firm, LOCAL_FIRM_ID) is None:
            db.add(Firm(id=LOCAL_FIRM_ID, name="Local (single tenant)"))
            db.commit()
    yield


app = FastAPI(title="GST ITC Resolution Workspace", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


for router in (clients.router, uploads.router, matching.router, items.router, claims.router):
    app.include_router(router)
