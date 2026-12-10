"""Explanations (XAI) of a decision, built only from the conditions and rules of the model.

For a decision the user can see: each condition with the numbers behind it and its yes/no
answer, whether that condition mattered for the rule that fired, the rule itself, and
"what would change the decision" (the rule reached if one deciding condition flipped).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from decision.model import CONDITIONS, CONDITION_CODES, ACTION_BY_CODE, Decision, find_rule


@dataclass(frozen=True)
class ConditionLine:
    code: str
    question: str
    evidence: str   # the numbers, in Arabic
    answer: bool
    mattered: bool  # False when the fired rule has "-" for this condition


def fmt(x: float) -> str:
    """A number for Arabic text: no trailing .0, thousands separators, ∞ for no demand."""
    if math.isinf(x):
        return "∞"
    return f"{x:,.0f}" if abs(x - round(x)) < 1e-9 else f"{x:,.1f}"


def money(x: float) -> str:
    """An amount in SAR with two decimals."""
    return f"{x:,.2f}"


def _evidence(d: Decision) -> dict[str, str]:
    a, m, pol = d.applicant, d.measures, d.policy
    who = "متقاعد" if a.retired else "موظف"
    service = "لا ينطبق (متقاعد)" if a.retired else f"{fmt(a.service_months)} شهرًا"
    default = "يوجد تعثر قائم" if a.has_default else "لا يوجد تعثر قائم"
    return {
        "C1": (f"القسط الجديد {money(m.installment)} ريال (إجمالي السداد {money(m.total_repayment)} على "
               f"{fmt(a.term_months)} شهرًا). نسبة الاستقطاع = الأقساط الحالية {money(a.obligations)} + القسط الجديد، "
               f"مقسومة على الراتب {money(a.salary)} = {fmt(m.dbr)}%، والحد لـ{who} {fmt(m.dbr_cap)}%"),
        "C2": (f"الدرجة الائتمانية {fmt(a.credit_score)} (الحد الأدنى {fmt(pol.min_credit_score)})، و{default}"),
        "C3": (f"مدة الخدمة: {service} (الحد الأدنى {fmt(pol.min_service_months)} شهرًا)"),
        "C4": (f"المبلغ المطلوب {money(a.amount)} ريال، وصلاحية الموظف حتى {money(pol.committee_threshold)} ريال"),
    }


def condition_lines(d: Decision) -> list[ConditionLine]:
    """One line per condition, in table order."""
    evidence = _evidence(d)
    pattern = dict(zip(CONDITION_CODES, d.rule.pattern))
    return [ConditionLine(c.code, c.question, evidence[c.code], d.values[c.code], pattern[c.code] != "-")
            for c in CONDITIONS]


def counterfactuals(d: Decision) -> list[str]:
    """For each deciding condition: the rule and actions if only that answer were different."""
    lines: list[str] = []
    for line in condition_lines(d):
        if not line.mattered:
            continue
        flipped = {**d.values, line.code: not d.values[line.code]}
        rule = find_rule(flipped)
        actions = "، ".join(ACTION_BY_CODE[a].label for a in rule.actions)
        answer = "نعم" if flipped[line.code] else "لا"
        lines.append(f"لو كانت إجابة {line.code} «{answer}» لانطبقت القاعدة {rule.number}: {actions}.")
    return lines


def structured_english(d: Decision) -> str:
    """The fired rule as a short IF / THEN sentence (structured English, Ch7)."""
    parts = [f"{c} = {'Y' if d.values[c] else 'N'}" for c, p in zip(CONDITION_CODES, d.rule.pattern) if p != "-"]
    return f"IF {' AND '.join(parts)} THEN {' + '.join(d.rule.actions)}"


def summary(d: Decision) -> str:
    """One Arabic paragraph: the decision and its reason."""
    actions = "، ثم ".join(a.label for a in d.actions)
    offer = f" بمبلغ {money(d.offered_amount)} ريال" if d.offered_amount else ""
    return f"القرار لطلب «{d.applicant.name}»: {actions}{offer}. السبب (القاعدة {d.rule.number}): {d.rule.reason}"
