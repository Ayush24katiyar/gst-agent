"""CSV export of mismatch items."""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence

from apps.api.models import MismatchItem

HEADER = ["id", "bucket", "owner", "status", "due_date", "notes"]


def items_to_csv(items: Sequence[MismatchItem]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(HEADER)
    for item in items:
        writer.writerow([item.id, item.bucket, item.owner or "", item.status,
                         item.due_date or "", item.notes or ""])
    return out.getvalue()
