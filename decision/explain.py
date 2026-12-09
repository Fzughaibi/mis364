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
    p, m, pol = d.product, d.measures, d.policy
    return {
        "C1": (f"المخزون المتوقع = {fmt(p.on_hand)} في المستودع + {fmt(p.incoming)} قادمة = {fmt(m.forecast)}، "
               f"والحد = {fmt(p.reorder_min)} × {fmt(1 + pol.low_stock_margin)} = {fmt(m.low_limit)}"),
        "C2": (f"أيام التغطية = {fmt(m.forecast)} ÷ {fmt(p.daily_demand)} يوميًا = {fmt(m.days_of_cover)} يوم، "
               f"والحد = {fmt(p.lead_time_days)} أيام توريد + {fmt(pol.safety_days)} أيام أمان = {fmt(m.cover_limit)}"),
        "C3": (f"أيام التغطية {fmt(m.days_of_cover)} (حد الركود {fmt(pol.slow_cover_days)})، "
               f"وتغير الطلب {fmt(p.trend_pct)}% (يعتبر متناقصًا عند {fmt(pol.falling_trend_pct)}% أو أقل)"),
        "C4": (f"الكمية = {fmt(p.reorder_max)} الحد الأعلى − {fmt(m.forecast)} = {fmt(m.order_qty)} وحدة، "
               f"القيمة = {fmt(m.order_qty)} × {money(p.unit_price)} × 1.15 = {money(m.order_value)} ريال "
               f"(حد الموافقة {fmt(pol.approval_threshold_sar)})"),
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
    qty = f" بكمية {fmt(d.measures.order_qty)} وحدة بقيمة {money(d.measures.order_value)} ريال شاملة الضريبة" if d.orders else ""
    return f"القرار لـ «{d.product.name}»: {actions}{qty}. السبب (القاعدة {d.rule.number}): {d.rule.reason}"
