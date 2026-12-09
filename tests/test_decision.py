"""Tests for the decision model, the decision table, the tree and the explanations."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from decision import explain
from decision.model import RULES, Policy, ProductInput, decide, days_of_cover, find_rule, validate
from decision.samples import sample_products
from decision.table import all_combinations, columns_per_rule, full_table
from decision.tree import path_for, to_dot

BASE = ProductInput("test", on_hand=50, incoming=0, reorder_min=100, reorder_max=400,
                    daily_demand=10, trend_pct=0, lead_time_days=3, unit_price=10.0)


def actions(p: ProductInput, policy: Policy | None = None) -> list[str]:
    return [a.code for a in decide(p, policy).actions]


# --- the decision table -----------------------------------------------------

def test_full_table_has_16_columns() -> None:
    assert len(full_table()) == 16 and len(all_combinations()) == 16


def test_every_combination_matches_exactly_one_rule() -> None:
    for values in all_combinations():
        assert sum(r.matches(values) for r in RULES) == 1


def test_simplified_rules_merge_two_full_columns_each() -> None:
    assert all(len(cols) == 2 for cols in columns_per_rule().values())


def test_find_rule_rejects_an_incomplete_table() -> None:
    with pytest.raises(KeyError):
        find_rule({"C1": True})


# --- one product per rule ---------------------------------------------------

def test_rule1_urgent_reorder() -> None:  # 50 units, 5 days of cover <= 3 + 3
    d = decide(replace(BASE, unit_price=1.0))
    assert d.rule.number == 1 and actions(replace(BASE, unit_price=1.0)) == ["A1"]


def test_rule2_urgent_needs_approval() -> None:  # 350 x 20 x 1.15 = 8050 > 5000
    assert decide(replace(BASE, unit_price=20.0)).rule.number == 2
    assert actions(replace(BASE, unit_price=20.0)) == ["A1", "A4"]


def test_rule3_normal_reorder() -> None:  # 100 units -> 10 days > 6
    p = replace(BASE, on_hand=100, unit_price=1.0)
    assert decide(p).rule.number == 3 and actions(p) == ["A2"]


def test_rule4_normal_needs_approval() -> None:
    assert decide(replace(BASE, on_hand=100, unit_price=50.0)).rule.number == 4


def test_rule5_reorder_and_review_min() -> None:  # above min x 1.1 but only 5 days of cover
    p = replace(BASE, on_hand=150, daily_demand=30, unit_price=1.0)
    assert decide(p).rule.number == 5 and actions(p) == ["A2", "A3"]


def test_rule6_review_min_with_approval() -> None:
    assert decide(replace(BASE, on_hand=150, daily_demand=30, unit_price=50.0)).rule.number == 6


def test_rule7_clear_slow_falling_product() -> None:  # 300 / 5 = 60 days > 45, demand -20%
    p = replace(BASE, on_hand=300, daily_demand=5, trend_pct=-20)
    assert decide(p).rule.number == 7 and actions(p) == ["A6"]


def test_rule8_no_action() -> None:
    p = replace(BASE, on_hand=300, daily_demand=5, trend_pct=0)
    assert decide(p).rule.number == 8 and actions(p) == ["A5"]


# --- boundaries and measures ------------------------------------------------

def test_low_stock_boundary_is_inclusive() -> None:
    assert decide(replace(BASE, on_hand=110, daily_demand=1)).values["C1"] is True
    assert decide(replace(BASE, on_hand=111, daily_demand=1)).values["C1"] is False


def test_incoming_orders_count_toward_forecast() -> None:
    assert decide(replace(BASE, incoming=200, daily_demand=1)).values["C1"] is False


def test_approval_threshold_is_strictly_above() -> None:
    # 350 units x price x 1.15 == 5000 exactly -> no approval
    price = 5000 / (350 * 1.15)
    d = decide(replace(BASE, unit_price=price))
    assert math.isclose(d.measures.order_value, 5000, abs_tol=0.01) and d.values["C4"] is False


def test_no_demand_means_infinite_cover() -> None:
    assert days_of_cover(100, 0) == math.inf
    assert decide(replace(BASE, on_hand=300, daily_demand=0, trend_pct=-50)).rule.number == 7


def test_policy_changes_the_decision() -> None:
    p = replace(BASE, on_hand=100, unit_price=50.0)
    assert decide(p).rule.number == 4
    assert decide(p, Policy(approval_threshold_sar=100_000)).rule.number == 3


def test_validate_rejects_bad_levels() -> None:
    assert validate(replace(BASE, reorder_max=50))
    assert validate(replace(BASE, on_hand=-1))
    assert validate(BASE) == []


# --- tree and explanation ---------------------------------------------------

@pytest.mark.parametrize("values", all_combinations())
def test_tree_reaches_the_same_rule_as_the_table(values: dict[str, bool]) -> None:
    assert path_for(values)[-1] == f"R{find_rule(values).number}"


def test_dot_highlights_the_path() -> None:
    dot = to_dot(decide(BASE))
    assert dot.startswith("digraph") and "penwidth=3" in dot


def test_explanation_marks_unused_conditions() -> None:
    d = decide(replace(BASE, unit_price=1.0))  # rule 1: C3 is "-"
    used = {line.code: line.mattered for line in explain.condition_lines(d)}
    assert used == {"C1": True, "C2": True, "C3": False, "C4": True}


def test_counterfactuals_name_other_rules() -> None:
    lines = explain.counterfactuals(decide(replace(BASE, unit_price=1.0)))
    assert len(lines) == 3 and "القاعدة 2" in lines[2]


def test_structured_english_lists_only_deciding_conditions() -> None:
    text = explain.structured_english(decide(replace(BASE, on_hand=300, daily_demand=5, trend_pct=-20)))
    assert text == "IF C1 = N AND C2 = N AND C3 = Y THEN A6"


# --- sample data ------------------------------------------------------------

def test_samples_have_30_valid_products() -> None:
    samples = sample_products()
    assert len(samples) == 30 and all(validate(p) == [] for p in samples.values())


def test_seed_low_products_are_ordered() -> None:
    samples = sample_products()
    for code in ("QFD-003", "QFD-006", "QFD-012", "QFD-017", "QFD-022", "QFD-026"):
        assert decide(samples[code]).orders, code


def test_saffron_is_proposed_for_clearance() -> None:
    assert decide(sample_products()["QFD-023"]).rule.number == 7
