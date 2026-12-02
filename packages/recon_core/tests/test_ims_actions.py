"""Action-suggester tests: every rule, deterministic, no LLM involved."""

from __future__ import annotations

from decimal import Decimal

from recon_core.ims_actions import ACCEPT, PENDING, REJECT, suggest_ims_actions


def test_clean_match_suggests_accept(make_record) -> None:
    plan = suggest_ims_actions(
        [make_record("ims", 1, "INV-001")],
        [make_record("books", 101, "INV-001")],
    )
    assert len(plan.actions) == 1
    action = plan.actions[0]
    assert action.action == ACCEPT
    assert action.changed is True
    assert action.books_rows == (101,)
    assert "SUGGEST_ACCEPT" in action.reason_codes
    assert plan.safe_itc == Decimal(1800)


def test_amount_difference_suggests_pending(make_record) -> None:
    plan = suggest_ims_actions(
        [make_record("ims", 1, "INV-001", taxable=10000)],
        [make_record("books", 101, "INV-001", taxable=12000)],
    )
    assert plan.actions[0].action == PENDING
    assert "VALUE_DIFF" in plan.actions[0].reason_codes
    assert plan.pending_itc == Decimal(1800)


def test_ims_not_in_books_suggests_pending(make_record) -> None:
    plan = suggest_ims_actions(
        [make_record("ims", 1, "INV-001")],
        [make_record("books", 101, "OTHER-999")],
    )
    assert plan.actions[0].action == PENDING
    assert plan.actions[0].needs_review is True
    assert "NOT_IN_BOOKS" in plan.actions[0].reason_codes


def test_books_not_in_ims_generates_follow_up(make_record) -> None:
    plan = suggest_ims_actions(
        [make_record("ims", 1, "INV-001")],
        [make_record("books", 101, "INV-001"), make_record("books", 102, "INV-002")],
    )
    assert len(plan.follow_ups) == 1
    follow_up = plan.follow_ups[0]
    assert follow_up.books_row == 102
    assert "SUPPLIER_NOT_FILED" in follow_up.reason_codes
    assert "INV-002" in follow_up.message
    assert "Alpha Traders" in follow_up.message
    assert "Nov 2025" in follow_up.message


def test_no_eligible_itc_suggests_reject(make_record) -> None:
    plan = suggest_ims_actions(
        [make_record("ims", 1, "INV-001", itc_available="N")],
        [make_record("books", 101, "INV-001")],
    )
    assert plan.actions[0].action == REJECT
    assert "NO_ITC_ELIGIBLE" in plan.actions[0].reason_codes


def test_existing_portal_action_is_kept(make_record) -> None:
    plan = suggest_ims_actions(
        [make_record("ims", 1, "INV-001", ims_action="A")],
        [make_record("books", 101, "INV-001")],
    )
    action = plan.actions[0]
    assert action.action == ACCEPT
    assert action.changed is False
    assert "KEEP_ACCEPTED" in action.reason_codes
    assert action.needs_review is False


def test_accepted_but_mismatched_flags_review(make_record) -> None:
    plan = suggest_ims_actions(
        [make_record("ims", 1, "INV-001", ims_action="A", taxable=10000)],
        [make_record("books", 101, "INV-001", taxable=15000)],
    )
    action = plan.actions[0]
    assert action.action == ACCEPT
    assert action.changed is False
    assert action.needs_review is True


def test_summary_aggregates_tax(make_record) -> None:
    plan = suggest_ims_actions(
        [
            make_record("ims", 1, "INV-001"),                       # accept (clean)
            make_record("ims", 2, "INV-002", itc_available="N"),    # reject
            make_record("ims", 3, "INV-003", taxable=99999),        # pending (diff)
        ],
        [
            make_record("books", 101, "INV-001"),
            make_record("books", 102, "INV-002"),
            make_record("books", 103, "INV-003", taxable=77777),
        ],
    )
    summary = plan.summary
    assert summary["actions"] == {"accept": 1, "reject": 1, "pending": 1, "needs_review": 1}
    assert summary["safe_itc"] == 1800
    assert summary["pending_itc"] == 1800
    assert summary["rejected_itc"] == 1800
    assert "14th" in summary["action_window_note"]
