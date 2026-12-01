"""Tunable matcher thresholds. No threshold is hard-coded in the matcher."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class MatcherConfig:
    date_tolerance_days: int = 3
    value_tolerance: Decimal = Decimal("1.00")
    tax_head_tolerance: Decimal = Decimal("1.00")
    min_score: float = 0.55
    high_confidence_at: float = 0.95
    auto_confidence_at: float = 0.85
    max_group_size: int = 3
    fuzzy_number_ratio: float = 0.85
