"""Export helpers for the IMS workflow.

Two deliverables:

1. Actions CSV — a review sheet with one row per IMS record: the portal-side
   document, the action already taken, the suggested action and the reason.
   The CA reviews it, then takes the actions on the portal or in the IMS
   offline tool.

2. Actions JSON — a provisional import file in the shape of the IMS offline
   tool / GSP "save action" payload. The exact field names are UNVERIFIED
   against a real offline-tool sample: a CA must validate the schema against
   one genuine portal export before relying on it in a pilot.

3. Follow-ups CSV — the in-books-but-not-in-IMS list with a ready-to-send
   vendor message per row.

All output is deterministic; nothing here involves an LLM.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import TextIO

from recon_core.ims_actions import ACCEPT, PENDING, REJECT, ImsAction, ImsActionPlan
from recon_core.models import InvoiceRecord

CSV_COLUMNS = [
    "Suggested Action", "Portal Action", "Supplier GSTIN", "Supplier Name",
    "Document Number", "Document Date", "Document Type",
    "Taxable Value", "IGST", "CGST", "SGST/UT", "CESS", "Needs Review", "Reason",
]

FOLLOW_UP_COLUMNS = [
    "Supplier GSTIN", "Supplier Name", "Document Number", "Document Date",
    "Taxable Value", "Tax Total", "Reason", "Message",
]


def _row(action: ImsAction, record: InvoiceRecord) -> list[object]:
    return [
        action.action, action.existing_action or "No Action",
        record.supplier_gstin, record.supplier_name or "",
        record.invoice_number, record.invoice_date.isoformat(),
        record.document_type,
        float(record.taxable_value), float(record.igst), float(record.cgst),
        float(record.sgst), float(record.cess),
        "Yes" if action.needs_review else "", action.reason,
    ]


def write_actions_csv(
    plan: ImsActionPlan, records: dict[int, InvoiceRecord], stream: TextIO
) -> None:
    writer = csv.writer(stream)
    writer.writerow(CSV_COLUMNS)
    for action in plan.actions:
        record = records[action.ims_row]
        writer.writerow(_row(action, record))


def write_follow_ups_csv(
    plan: ImsActionPlan, records: dict[int, InvoiceRecord], stream: TextIO
) -> None:
    writer = csv.writer(stream)
    writer.writerow(FOLLOW_UP_COLUMNS)
    for follow_up in plan.follow_ups:
        record = records[follow_up.books_row]
        writer.writerow([
            record.supplier_gstin, record.supplier_name or "",
            record.invoice_number, record.invoice_date.isoformat(),
            float(record.taxable_value), float(record.tax_total),
            follow_up.reason, follow_up.message,
        ])


def build_action_json(
    plan: ImsActionPlan,
    records: dict[int, InvoiceRecord],
    recipient_gstin: str,
    period: str,
) -> dict:
    """UNVERIFIED provisional schema for the IMS offline tool / GSP import.

    A CA must check the field names against one real offline-tool export
    before this file is used in a pilot.
    """
    action_codes = {ACCEPT: "A", REJECT: "R", PENDING: "P"}
    payload = []
    for action in plan.actions:
        record = records[action.ims_row]
        payload.append({
            "ctin": record.supplier_gstin,
            "num": record.invoice_number,
            "dt": record.invoice_date.strftime("%d-%m-%Y"),
            "typ": record.document_type,
            "action": action_codes[action.action],
        })
    return {"gstin": recipient_gstin, "fp": period, "records": payload}


def write_actions_json(
    plan: ImsActionPlan,
    records: dict[int, InvoiceRecord],
    recipient_gstin: str,
    period: str,
    path: str | Path,
) -> None:
    payload = build_action_json(plan, records, recipient_gstin, period)
    Path(path).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
