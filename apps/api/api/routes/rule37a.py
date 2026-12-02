"""Rule 37A tracker and CSV export (stateless)."""

from __future__ import annotations

import csv
import io
from datetime import date

from fastapi import APIRouter
from fastapi.responses import Response
from recon_core.rule37a import Supplier3bStatus as Core3bStatus
from recon_core.rule37a import build_rule37a_plan

from apps.api.schemas.contracts import Rule37aRequest, record_json

router = APIRouter(prefix="/api", tags=["rule37a"])


def _build(body: Rule37aRequest):
    statuses = [
        Core3bStatus(
            supplier_gstin=s.supplier_gstin,
            supplier_name=s.supplier_name,
            fp=s.fp,
            status=s.status,
            filed_date=date.fromisoformat(s.filed_date) if s.filed_date else None,
        )
        for s in body.statuses
    ]
    return build_rule37a_plan(body.books, statuses)


def _tracker_json(body: Rule37aRequest, plan) -> dict:
    return {
        "gstin": body.gstin,
        "status_uploaded": len(body.statuses),
        "summary": plan.summary,
        "suppliers": [
            {
                "gstin": s["gstin"],
                "name": s["name"],
                "state": s["state"],
                "total": s["total"],
                "months": s["months"],
                "message": s["message"],
            }
            for s in plan.per_supplier.values()
        ],
        "rows": [
            {
                "state": row.state,
                "deadline": row.deadline.isoformat() if row.deadline else None,
                "reason_codes": list(row.reason_codes),
                "reason": row.reason,
                "invoice": record_json(row.invoice),
            }
            for row in plan.rows
        ],
    }


@router.post("/rule37a/tracker")
def rule37a_tracker(body: Rule37aRequest):
    return _tracker_json(body, _build(body))


@router.post("/rule37a/export")
def rule37a_export(body: Rule37aRequest):
    plan = _build(body)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "State", "Supplier GSTIN", "Supplier Name", "Document Number",
        "Document Date", "Period", "Taxable Value", "IGST", "CGST",
        "SGST", "CESS", "Tax Total", "Deadline", "Reason",
    ])
    for row in plan.rows:
        record = row.invoice
        writer.writerow([
            row.state, record.supplier_gstin, record.supplier_name or "",
            record.invoice_number, record.invoice_date.isoformat(), record.period,
            float(record.taxable_value), float(record.igst), float(record.cgst),
            float(record.sgst), float(record.cess), float(record.tax_total),
            row.deadline.isoformat() if row.deadline else "", row.reason,
        ])
    return Response(
        content=out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rule37a.csv"'},
    )
