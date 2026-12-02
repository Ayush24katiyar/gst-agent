from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.models import Client, Gstin, Invoice, MismatchItem, Period
from apps.api.services.serializers import safe_amount

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    clients = db.scalars(select(Client).where(Client.firm_id == LOCAL_FIRM_ID)).all()
    periods = db.scalars(select(Period).where(Period.firm_id == LOCAL_FIRM_ID)).all()
    rows = []
    totals = {"clients": len(clients), "periods": len(periods),
              "open_items": 0, "safe_amount": 0.0}
    for p in periods:
        client = db.get(Client, p.client_id)
        gstin = db.get(Gstin, p.gstin_id)
        invoices = db.scalars(select(Invoice).where(
            Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == p.id)).all()
        items = db.scalars(select(MismatchItem).where(
            MismatchItem.firm_id == LOCAL_FIRM_ID, MismatchItem.period_id == p.id)).all()
        by_bucket: dict[str, int] = {}
        open_items = 0
        for i in items:
            by_bucket[i.bucket] = by_bucket.get(i.bucket, 0) + 1
            if i.status == "open":
                open_items += 1
        safe = safe_amount(list(invoices))
        totals["open_items"] += open_items
        totals["safe_amount"] += safe
        rows.append({
            "id": p.id, "fp": p.fp,
            "client_id": p.client_id, "client_name": client.name if client else "",
            "gstin": gstin.gstin if gstin else "",
            "items": {"total": len(items), "open": open_items, "by_bucket": by_bucket},
            "invoices": {"2B": sum(1 for i in invoices if i.source == "2B"),
                         "books": sum(1 for i in invoices if i.source == "books"),
                         "ims": sum(1 for i in invoices if i.source == "ims")},
            "safe_amount": safe,
        })
    rows.sort(key=lambda r: (r["client_name"], r["fp"]), reverse=False)
    return {"totals": totals, "periods": rows}
