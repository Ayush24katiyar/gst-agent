from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import LOCAL_USER, owned
from apps.api.models import Claim, MatchRun, MismatchItem, Period
from apps.api.services.claims import check_claim
from apps.api.services.exporter import items_to_csv
from apps.api.services.serializers import period_invoices

router = APIRouter(prefix="/api", tags=["claims"])


@router.post("/periods/{period_id}/claims/check")
def check_pre_filing(period_id: str, body: dict, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    return check_claim(db, period_id, Decimal(str(body["planned_credit"])), created_by=LOCAL_USER)


@router.get("/periods/{period_id}/claims")
def period_claims(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    rows = db.scalars(select(Claim).where(
        Claim.firm_id == LOCAL_FIRM_ID, Claim.period_id == period_id
    ).order_by(Claim.created_at.desc())).all()
    return [{"id": c.id, "planned_credit": float(c.planned_credit),
             "safe_amount": float(c.safe_amount), "warning": c.warning,
             "created_at": c.created_at.isoformat()} for c in rows]


@router.get("/periods/{period_id}/export")
def export_items(period_id: str, run_id: str | None = None,
                 db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    if run_id is None:
        latest = db.scalars(select(MatchRun).where(
            MatchRun.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id
        ).order_by(MatchRun.created_at.desc())).first()
        run_id = latest.id if latest else ""
    rows = db.scalars(select(MismatchItem).where(
        MismatchItem.firm_id == LOCAL_FIRM_ID, MismatchItem.period_id == period_id,
        MismatchItem.run_id == run_id)).all()
    invoices = period_invoices(db, period_id)
    return Response(content=items_to_csv(rows, invoices), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=items.csv"})
