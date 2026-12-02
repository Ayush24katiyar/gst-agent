"""FastAPI app factory for the stateless compute service.

This API stores nothing. The browser keeps every client, upload, match run and
item in IndexedDB; these routes only parse files and run the deterministic
recon_core engines, returning results to the caller.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from recon_core.errors import ReconError

from apps.api.api.routes import claims, export, ims, match, parse, rule37a

app = FastAPI(
    title="GST ITC Resolution Compute API",
    description="Stateless parsing and reconciliation engine for the local-first workspace.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    # Production Vercel deployments (the UI reaches the API through a
    # same-origin rewrite, so this is defence in depth for direct calls).
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ReconError)
async def recon_error_handler(_request: Request, exc: ReconError) -> JSONResponse:
    """Domain validation errors become 422s with a readable detail."""
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


for router in (
    parse.router,
    match.router,
    ims.router,
    rule37a.router,
    claims.router,
    export.router,
):
    app.include_router(router)
