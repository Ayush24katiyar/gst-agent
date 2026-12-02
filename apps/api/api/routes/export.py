"""CSV exports (stateless; the browser supplies the rows)."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import Response
from recon_core.exports import items_to_csv

from apps.api.schemas.contracts import ItemsExportRequest, record_json

router = APIRouter(prefix="/api", tags=["export"])


@router.post("/export/items")
def export_items(body: ItemsExportRequest):
    rows = [
        {
            "id": item.id,
            "bucket": item.bucket,
            "status": item.status,
            "owner": item.owner,
            "due_date": item.due_date,
            "notes": item.notes,
            "two_b": record_json(item.two_b) if item.two_b else None,
            "books": [record_json(record) for record in item.books],
        }
        for item in body.items
    ]
    return Response(
        content=items_to_csv(rows),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="items.csv"'},
    )
