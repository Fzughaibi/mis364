"""Tests for the finance decision model, the decision table, the tree and the explanations."""

from __future__ import annotations

from dataclasses import replace

import pytest

from decision import explain
from decision.model import RULES, Applicant, Policy, decide, find_rule, measure, validate
from decision.samples import sample_applicants
from decision.table import all_combinations, columns_per_rule, full_table
from decision.tree import path_for, to_dot

# 60 months at 4% flat: installment = amount * 1.2 / 60 = amount / 50
BASE = Applicant("test", salary=15_000, obligations=1_500, amount=100_000, term_months=60,
                 credit_score=700, has_default=False, service_months=36)


def rule_of(a: Applicant, policy: Policy | None = None) -> int:
    return decide(a, policy).rule.number


def codes(a: Applicant) -> list[str]:
    return [x.code for x in decide(a).actions]


# --- the decision table -----------------------------------------------------

def test_full_table_has_16_columns() -> None:
    assert len(full_table()) == 16 and len(all_combinations()) == 16


def test_every_combination_matches_exactly_one_rule() -> None:
    for values in all_combinations():
        assert sum(r.matches(values) for r in RULES) == 1


def test_simplified_table_covers_all_16_cases() -> None:
    merged = columns_per_rule()
    assert len(RULES) == 7 and sum(len(c) for c in merged.values()) == 16
    assert len(merged[7]) == 8  # bad credit rejects whatever the other conditions are


def test_find_rule_rejects_an_incomplete_input() -> None:
    with pytest.raises(KeyError):
        find_rule({"C1": True})


# --- one application per rule -------------------------------------------------

def test_rule1_approve() -> None:
    assert rule_of(BASE) == 1 and codes(BASE) == ["A1"]


def test_rule2_approve_with_committee() -> None:  # 200k / 50 = 4000 -> (1500 + 4000) / 25000 = 22%
    a = replace(BASE, salary=25_000, amount=200_000)
    assert rule_of(a) == 2 and codes(a) == ["A1", "A3"]


def test_rule3_offer_lower_amount() -> None:  # 140k / 50 = 2800 -> 2800 / 7000 = 40%
    a = replace(BASE, salary=7_000, obligations=0, amount=140_000)
    assert rule_of(a) == 3 and codes(a) == ["A2"]


def test_rule4_lower_amount_and_committee() -> None:
    a = replace(BASE, salary=12_000, amount=200_000)
    assert rule_of(a) == 4 and codes(a) == ["A2", "A3"]


def test_rule5_short_service_goes_to_committee() -> None:
    assert rule_of(replace(BASE, service_months=6)) == 5


def test_rule6_short_service_and_high_burden_rejects() -> None:
    assert rule_of(replace(BASE, service_months=6, salary=6_000)) == 6


def test_rule7_bad_credit_rejects() -> None:
    assert rule_of(replace(BASE, credit_score=550)) == 7
    assert rule_of(replace(BASE, has_default=True)) == 7


# --- calculations and boundaries ------------------------------------------------

def test_installment_and_dbr() -> None:
    m = measure(BASE, Policy())
    assert m.installment == 2_000 and m.dbr == pytest.approx(23.33, abs=0.01)


def test_dbr_cap_is_inclusive() -> None:  # (0 + 2500) / 7500 = 33.33%
    a = replace(BASE, salary=7_500, obligations=0, amount=125_000)
    assert decide(a, Policy(dbr_cap_employee=33.34)).values["C1"] is True
    assert decide(a, Policy(dbr_cap_employee=33.32)).values["C1"] is False


def test_retirees_use_the_lower_cap_and_skip_service() -> None:
    a = replace(BASE, salary=10_000, obligations=0, amount=140_000, retired=True, service_months=0)  # 28%
    d = decide(a)
    assert d.measures.dbr_cap == 25.0 and d.values["C1"] is False and d.values["C3"] is True


def test_reduced_offer_fits_the_cap() -> None:
    d = decide(replace(BASE, salary=9_000, obligations=1_200, amount=120_000))
    offered = replace(d.applicant, amount=d.offered_amount)
    assert d.rule.number == 3 and decide(offered).values["C1"] is True


def test_offer_below_minimum_is_flagged() -> None:
    d = decide(replace(BASE, salary=6_000, obligations=1_950, amount=50_000))
    assert d.offer_below_minimum


def test_committee_threshold_is_strictly_above() -> None:
    a = replace(BASE, salary=40_000, amount=150_000)
    assert decide(a).values["C4"] is False
    assert decide(replace(a, amount=150_001)).values["C4"] is True


def test_policy_changes_the_decision() -> None:
    a = replace(BASE, credit_score=620)
    assert rule_of(a) == 1 and rule_of(a, Policy(min_credit_score=650)) == 7


def test_validate_rejects_bad_input() -> None:
    assert validate(replace(BASE, term_months=72))
    assert validate(replace(BASE, salary=0))
    assert validate(replace(BASE, credit_score=950))
    assert validate(BASE) == []


# --- tree and explanation ---------------------------------------------------------

@pytest.mark.parametrize("values", all_combinations())
def test_tree_reaches_the_same_rule_as_the_table(values: dict[str, bool]) -> None:
    assert path_for(values)[-1] == f"R{find_rule(values).number}"


def test_dot_highlights_the_path() -> None:
    dot = to_dot(decide(BASE))
    assert dot.startswith("digraph") and "penwidth=3" in dot


def test_explanation_marks_unused_conditions() -> None:
    d = decide(replace(BASE, credit_score=500))  # rule 7: only C2 matters
    used = {line.code: line.mattered for line in explain.condition_lines(d)}
    assert used == {"C1": False, "C2": True, "C3": False, "C4": False}


def test_counterfactuals_name_other_rules() -> None:
    lines = explain.counterfactuals(decide(BASE))
    assert len(lines) == 4 and "القاعدة 3" in lines[0]


def test_structured_english_lists_only_deciding_conditions() -> None:
    assert explain.structured_english(decide(replace(BASE, has_default=True))) == "IF C2 = N THEN A4"


# --- sample data -------------------------------------------------------------------

def test_samples_are_valid_and_cover_every_rule() -> None:
    samples = sample_applicants()
    assert all(validate(a) == [] for a in samples.values())
    assert {decide(a).rule.number for a in samples.values()} == {r.number for r in RULES}
