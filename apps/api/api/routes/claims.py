"""Pre-filing credit check (stateless)."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter
from recon_core.claims import check_claim

from apps.api.schemas.contracts import ClaimRequest

router = APIRouter(prefix="/api", tags=["claims"])


@router.post("/claims/check")
def claims_check(body: ClaimRequest):
    return check_claim(body.two_b, Decimal(str(body.planned_credit)))
