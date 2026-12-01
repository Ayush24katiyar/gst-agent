from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import LOCAL_USER, owned
from apps.api.models import MismatchItem, Period
from apps.api.services.claims import check_claim
from apps.api.services.exporter import items_to_csv

router = APIRouter(prefix="/api", tags=["claims"])


@router.post("/periods/{period_id}/claims/check")
def check_pre_filing(period_id: str, body: dict, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    return check_claim(db, period_id, Decimal(str(body["planned_credit"])), created_by=LOCAL_USER)


@router.get("/periods/{period_id}/export")
def export_items(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    rows = db.scalars(select(MismatchItem).where(MismatchItem.firm_id == LOCAL_FIRM_ID,
                                                MismatchItem.period_id == period_id)).all()
    return Response(content=items_to_csv(rows), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=items.csv"})
