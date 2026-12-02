"""Export tests: actions CSV, follow-up CSV and the provisional JSON payload."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from recon_core.ims_actions import suggest_ims_actions
from recon_core.ims_export import (
    build_action_json,
    write_actions_csv,
    write_actions_json,
    write_follow_ups_csv,
)


def make_plan(make_record):
    ims = [
        make_record("ims", 1, "INV-001"),
        make_record("ims", 2, "INV-002", itc_available="N"),
    ]
    books = [
        make_record("books", 101, "INV-001"),
        make_record("books", 102, "INV-002"),
        make_record("books", 103, "INV-003"),
    ]
    plan = suggest_ims_actions(ims, books)
    ims_records = {r.source_row: r for r in ims}
    all_records = {r.source_row: r for r in ims + books}
    return plan, ims_records, all_records


def test_actions_csv_rows(make_record) -> None:
    plan, ims_records, _ = make_plan(make_record)
    stream = io.StringIO()
    write_actions_csv(plan, ims_records, stream)
    rows = list(csv.reader(io.StringIO(stream.getvalue())))
    assert rows[0][0] == "Suggested Action"
    actions = {row[0] for row in rows[1:]}
    assert actions == {"ACCEPT", "REJECT"}
    assert len(rows) == 3


def test_follow_ups_csv_rows(make_record) -> None:
    plan, _, all_records = make_plan(make_record)
    stream = io.StringIO()
    write_follow_ups_csv(plan, all_records, stream)
    rows = list(csv.reader(io.StringIO(stream.getvalue())))
    assert rows[0][0] == "Supplier GSTIN"
    assert len(rows) == 2  # header + one follow-up


def test_action_json_shape(make_record) -> None:
    plan, ims_records, _ = make_plan(make_record)
    payload = build_action_json(plan, ims_records, "27DDDDD0000D1Z1", "112025")
    assert payload["gstin"] == "27DDDDD0000D1Z1"
    assert payload["fp"] == "112025"
    assert len(payload["records"]) == 2
    actions = {r["action"] for r in payload["records"]}
    assert actions == {"A", "R"}


def test_action_json_file(make_record, tmp_path: Path) -> None:
    plan, ims_records, _ = make_plan(make_record)
    out = tmp_path / "ims_actions.json"
    write_actions_json(plan, ims_records, "27DDDDD0000D1Z1", "112025", out)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["fp"] == "112025"
