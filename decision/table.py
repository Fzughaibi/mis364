"""The full decision table (all 16 combinations) and how it reduces to the simplified one.

Course Ch7 builds the full table first, then merges columns that give the same actions and
puts "-" where a condition does not change the decision. This module does that check in code,
so the app (and the tests) can show that the 8 simplified rules cover all 16 cases exactly once.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from decision.model import CONDITION_CODES, RULES, Rule, find_rule


@dataclass(frozen=True)
class FullColumn:
    """One column of the full table: a yes/no for every condition, and the rule it falls under."""

    number: int
    values: dict[str, bool]
    rule: Rule

    @property
    def pattern(self) -> tuple[str, ...]:
        return tuple("Y" if self.values[c] else "N" for c in CONDITION_CODES)


def all_combinations() -> list[dict[str, bool]]:
    """Every yes/no combination of the conditions, in the course's order (Y first)."""
    return [dict(zip(CONDITION_CODES, combo)) for combo in product((True, False), repeat=len(CONDITION_CODES))]


def full_table() -> list[FullColumn]:
    """The 16 columns of the full table, each mapped to its simplified rule."""
    return [FullColumn(i, values, find_rule(values)) for i, values in enumerate(all_combinations(), start=1)]


def columns_per_rule() -> dict[int, list[int]]:
    """For each simplified rule, the full-table columns it replaces."""
    merged: dict[int, list[int]] = {r.number: [] for r in RULES}
    for column in full_table():
        merged[column.rule.number].append(column.number)
    return merged
