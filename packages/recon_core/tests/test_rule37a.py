"""Tests for the Rule 37A supplier status parser and tracker."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from recon_core.errors import InvalidValueError, MissingColumnError
from recon_core.parsers.supplier_3b import parse_supplier_3b_status
from recon_core.rule37a import (
    REVERSAL_DUE,
    SAFE,
    UNKNOWN,
    build_rule37a_plan,
    deadline_for_fp,
    format_fp,
    supplier_message,
)

FIXTURES = Path(__file__).parent / "synthetic"


def test_parse_supplier_status_csv() -> None:
    statuses = parse_supplier_3b_status(FIXTURES / "supplier_3b_smoke.csv")
    assert len(statuses) == 3
    assert [s.status for s in statuses] == ["filed", "not_filed", "filed"]
    assert statuses[0].filed_date == date(2025, 12, 20)
    assert statuses[1].filed_date is None
    assert statuses[0].fp == "112025"


def test_parse_supplier_status_bad_value(tmp_path: Path) -> None:
    bad = tmp_path / "status.csv"
    bad.write_text(
        "Supplier GSTIN,Return Period,GSTR-3B Status\n"
        "27AAAAA0000A1Z5,112025,Maybe\n",
        encoding="utf-8",
    )
    with pytest.raises(InvalidValueError):
        parse_supplier_3b_status(bad)


def test_parse_supplier_status_missing_columns(tmp_path: Path) -> None:
    bad = tmp_path / "status.csv"
    bad.write_text("Supplier GSTIN,Return Period\n27AAAAA0000A1Z5,112025\n", encoding="utf-8")
    with pytest.raises(MissingColumnError):
        parse_supplier_3b_status(bad)


def test_deadline_for_fp() -> None:
    assert deadline_for_fp("112025") == date(2026, 9, 30)  # FY 2025-26
    assert deadline_for_fp("042026") == date(2027, 9, 30)  # FY 2026-27
    assert deadline_for_fp("032026") == date(2026, 9, 30)  # FY 2025-26


def test_format_fp() -> None:
    assert format_fp("112025") == "Nov 2025"
    assert format_fp("weird") == "weird"


def test_plan_flags_states(make_record) -> None:
    from recon_core.rule37a import Supplier3bStatus

    books = [
        make_record("books", 101, "INV-001", gstin="27AAAAA0000A1Z5"),
        make_record("books", 102, "INV-002", gstin="27BBBBB0000B1Z9"),
        make_record("books", 103, "INV-003", gstin="27CCCCC0000C1Z3"),
    ]
    statuses = [
        Supplier3bStatus("27AAAAA0000A1Z5", "Alpha", "112025", "filed"),
        Supplier3bStatus("27BBBBB0000B1Z9", "Beta", "112025", "not_filed"),
    ]
    plan = build_rule37a_plan(books, statuses)
    assert [r.state for r in plan.rows] == [SAFE, REVERSAL_DUE, UNKNOWN]
    assert plan.reversal_total == 1800  # INV-002 tax total
    assert plan.unknown_total == 1800  # INV-003 tax total
    summary = plan.summary
    assert summary["states"] == {"safe": 1, "reversal_due": 1, "unknown": 1}
    assert summary["suppliers_unfiled"] == 1


def test_plan_skips_credit_notes(make_record) -> None:
    from recon_core.rule37a import Supplier3bStatus

    books = [
        make_record("books", 101, "INV-001", gstin="27AAAAA0000A1Z5"),
        make_record("books", 102, "CN-1", gstin="27AAAAA0000A1Z5", doc_type="credit note"),
    ]
    plan = build_rule37a_plan(
        books,
        [Supplier3bStatus("27AAAAA0000A1Z5", "Alpha", "112025", "not_filed")],
    )
    assert len(plan.rows) == 1
    assert plan.rows[0].state == REVERSAL_DUE


def test_latest_status_wins(make_record) -> None:
    from recon_core.rule37a import Supplier3bStatus

    books = [make_record("books", 101, "INV-001", gstin="27AAAAA0000A1Z5")]
    statuses = [
        Supplier3bStatus("27AAAAA0000A1Z5", "Alpha", "112025", "not_filed"),
        Supplier3bStatus("27AAAAA0000A1Z5", "Alpha", "112025", "filed"),
    ]
    plan = build_rule37a_plan(books, statuses)
    assert plan.rows[0].state == SAFE


def test_supplier_message() -> None:
    message = supplier_message(
        "27BBBBB0000B1Z9", "Beta Works", "112025", 1800,
        date(2026, 9, 30), firm="CA Firm",
    )
    assert "Beta Works" in message
    assert "Nov 2025" in message
    assert "30/09/2026" in message
    assert "₹1800" in message
    assert "CA Firm" in message
