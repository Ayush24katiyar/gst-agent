"""IMS action planning and export (stateless)."""

from __future__ import annotations

import io
import json
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from recon_core.ims_actions import suggest_ims_actions
from recon_core.ims_export import build_action_json, write_actions_csv

from apps.api.schemas.contracts import ImsRequest, record_json

router = APIRouter(prefix="/api", tags=["ims"])


def _plan(body: ImsRequest):
    if not body.ims:
        raise HTTPException(status_code=422, detail="Upload the IMS download first (kind=ims)")
    for record in body.ims + body.books:
        record.period = body.period_fp
    return suggest_ims_actions(body.ims, body.books)


@router.post("/ims/plan")
def ims_plan(body: ImsRequest):
    plan = _plan(body)
    ims_by_row = {r.source_row: r for r in body.ims}
    books_by_row = {r.source_row: r for r in body.books}

    actions = [
        {
            "ims_row": a.ims_row,
            "action": a.action,
            "existing_action": a.existing_action,
            "changed": a.changed,
            "needs_review": a.needs_review,
            "confidence": a.confidence,
            "reason_codes": list(a.reason_codes),
            "reason": a.reason,
            "ims": record_json(ims_by_row[a.ims_row]),
            "books": [
                record_json(books_by_row[row])
                for row in a.books_rows
                if row in books_by_row
            ],
        }
        for a in plan.actions
    ]
    follow_ups = [
        {
            "books_row": f.books_row,
            "reason_codes": list(f.reason_codes),
            "reason": f.reason,
            "message": f.message,
            "books": record_json(books_by_row[f.books_row]),
        }
        for f in plan.follow_ups
        if f.books_row in books_by_row
    ]
    return {"summary": plan.summary, "actions": actions, "follow_ups": follow_ups}


@router.post("/ims/export")
def ims_export(
    body: ImsRequest,
    format: Literal["csv", "json"] = Query(default="csv"),
):
    plan = _plan(body)
    records = {r.source_row: r for r in body.ims}
    if format == "json":
        payload = build_action_json(plan, records, body.gstin, body.period_fp)
        return Response(
            content=json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="ims_actions.json"'},
        )
    out = io.StringIO()
    write_actions_csv(plan, records, out)
    return Response(
        content=out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="ims_actions.csv"'},
    )
