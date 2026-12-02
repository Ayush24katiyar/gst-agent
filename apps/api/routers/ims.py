from __future__ import annotations

import io
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from recon_core.ims_export import build_action_json, write_actions_csv
from sqlalchemy.orm import Session

from apps.api.db import get_db
from apps.api.deps import owned
from apps.api.models import Gstin, Period
from apps.api.services.ims import compute_ims_plan
from apps.api.services.serializers import invoice_json, period_invoices

router = APIRouter(prefix="/api", tags=["ims"])


@router.post("/periods/{period_id}/ims/actions")
def ims_actions(period_id: str, db: Session = Depends(get_db)):
    period = owned(db, Period, period_id)
    try:
        plan, _ = compute_ims_plan(db, period)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    invoices = period_invoices(db, period_id)
    ims_rows = {i.source_row: i.id for i in invoices.values() if i.source == "ims"}
    books_rows = {i.source_row: i.id for i in invoices.values() if i.source == "books"}
    actions = []
    for a in plan.actions:
        actions.append({
            "ims_row": a.ims_row, "action": a.action,
            "existing_action": a.existing_action, "changed": a.changed,
            "needs_review": a.needs_review, "confidence": a.confidence,
            "reason_codes": list(a.reason_codes), "reason": a.reason,
            "ims": invoice_json(invoices[ims_rows[a.ims_row]]),
            "books": [invoice_json(invoices[books_rows[r]])
                      for r in a.books_rows if r in books_rows],
        })
    follow_ups = []
    for f in plan.follow_ups:
        follow_ups.append({
            "books_row": f.books_row, "reason_codes": list(f.reason_codes),
            "reason": f.reason, "message": f.message,
            "books": invoice_json(invoices[books_rows[f.books_row]]),
        })
    return {"period_id": period_id, "summary": plan.summary,
            "actions": actions, "follow_ups": follow_ups}


@router.get("/periods/{period_id}/ims/actions/export")
def ims_actions_export(
    period_id: str,
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    db: Session = Depends(get_db),
):
    period = owned(db, Period, period_id)
    try:
        plan, records = compute_ims_plan(db, period)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if format == "json":
        gstin = db.get(Gstin, period.gstin_id)
        payload = build_action_json(plan, records, gstin.gstin if gstin else "", period.fp)
        content = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        return Response(content=content, media_type="application/json",
                        headers={"Content-Disposition":
                                 "attachment; filename=ims_actions.json"})
    out = io.StringIO()
    write_actions_csv(plan, records, out)
    return Response(content=out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition":
                             "attachment; filename=ims_actions.csv"})
