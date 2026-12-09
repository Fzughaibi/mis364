"""The reorder decision model: inputs, policy, the four conditions, the actions and the rules.

This is the logical model of the case study (course Ch7). It is pure, rule-based code with no
AI inside: the same inputs always give the same decision, and every decision names the rule
of the decision table that produced it, so it can be explained (XAI).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

VAT_RATE = 0.15  # Saudi VAT on purchases


@dataclass(frozen=True)
class Policy:
    """Company policy values the rules compare against (editable in the app's sidebar)."""

    low_stock_margin: float = 0.10       # stock is "low" at or below reorder min x (1 + margin)
    safety_days: float = 3.0             # extra days added to the supplier lead time
    slow_cover_days: float = 45.0        # more days of cover than this counts as overstock
    falling_trend_pct: float = -10.0     # demand change at or below this counts as falling
    approval_threshold_sar: float = 5000.0  # orders above this (incl. VAT) need a manager


@dataclass(frozen=True)
class ProductInput:
    """What the user enters (or picks from the sample products) for one product."""

    name: str
    on_hand: float           # units in the warehouse now
    incoming: float          # units already on confirmed purchase orders
    reorder_min: float       # minimum stock level (reorder point)
    reorder_max: float       # maximum stock level (order up to this)
    daily_demand: float      # average units sold per day over the last 28 days
    trend_pct: float         # change in demand over the last 28 days, in percent
    lead_time_days: float    # supplier lead time in days
    unit_price: float        # supplier unit price before VAT, SAR

    @property
    def forecast(self) -> float:
        """Forecast stock: on hand plus incoming orders."""
        return self.on_hand + self.incoming


@dataclass(frozen=True)
class Condition:
    """One condition (row) of the decision table."""

    code: str
    question: str  # Arabic, phrased as a yes/no question


@dataclass(frozen=True)
class Action:
    """One action (row in the lower half of the decision table)."""

    code: str
    label: str
    tone: str  # used for colour in the app: urgent, order, review, approval, none, clear


CONDITIONS: tuple[Condition, ...] = (
    Condition("C1", "هل المخزون المتوقع ≤ الحد الأدنى × (1 + هامش الأمان)؟"),
    Condition("C2", "هل أيام التغطية ≤ مدة التوريد + أيام الأمان؟"),
    Condition("C3", "هل المنتج راكد؟ (أيام التغطية أكثر من حد الركود والطلب متناقص)"),
    Condition("C4", "هل قيمة أمر الشراء شاملة الضريبة > حد الموافقة؟"),
)

ACTIONS: tuple[Action, ...] = (
    Action("A1", "إعادة طلب عاجلة", "urgent"),
    Action("A2", "إعادة طلب عادية", "order"),
    Action("A3", "مراجعة الحد الأدنى للمنتج", "review"),
    Action("A4", "رفع أمر الشراء لموافقة المدير", "approval"),
    Action("A5", "لا حاجة للطلب الآن", "none"),
    Action("A6", "تصفية المنتج (عرض ترويجي أو خصم)", "clear"),
)

ACTION_BY_CODE: dict[str, Action] = {a.code: a for a in ACTIONS}
CONDITION_CODES: tuple[str, ...] = tuple(c.code for c in CONDITIONS)

Pattern = tuple[str, ...]  # one entry per condition: "Y", "N" or "-" (does not matter)


@dataclass(frozen=True)
class Rule:
    """One column of the simplified decision table."""

    number: int
    pattern: Pattern
    actions: tuple[str, ...]
    reason: str  # Arabic: the business reason behind the rule

    def matches(self, values: dict[str, bool]) -> bool:
        """True when every non '-' entry equals the condition's value."""
        return all(p == "-" or (p == "Y") == values[c] for c, p in zip(CONDITION_CODES, self.pattern))


RULES: tuple[Rule, ...] = (
    Rule(1, ("Y", "Y", "-", "N"), ("A1",),
         "المخزون منخفض وسينفد قبل وصول الطلب، وقيمة الطلب ضمن صلاحية النظام."),
    Rule(2, ("Y", "Y", "-", "Y"), ("A1", "A4"),
         "المخزون منخفض وسينفد قبل وصول الطلب، لكن قيمة الطلب تتجاوز حد الموافقة."),
    Rule(3, ("Y", "N", "-", "N"), ("A2",),
         "المخزون منخفض لكنه يكفي حتى يصل الطلب، وقيمة الطلب ضمن صلاحية النظام."),
    Rule(4, ("Y", "N", "-", "Y"), ("A2", "A4"),
         "المخزون منخفض لكنه يكفي حتى يصل الطلب، وقيمة الطلب تتجاوز حد الموافقة."),
    Rule(5, ("N", "Y", "-", "N"), ("A2", "A3"),
         "المخزون فوق الحد الأدنى لكنه لا يكفي حتى يصل الطلب: الحد الأدنى أقل من اللازم."),
    Rule(6, ("N", "Y", "-", "Y"), ("A2", "A3", "A4"),
         "المخزون فوق الحد الأدنى لكنه لا يكفي حتى يصل الطلب، وقيمة الطلب تتجاوز حد الموافقة."),
    Rule(7, ("N", "N", "Y", "-"), ("A6",),
         "المخزون كافٍ لفترة طويلة والطلب عليه يتناقص، فالأفضل تصريفه بدل تخزينه."),
    Rule(8, ("N", "N", "N", "-"), ("A5",),
         "المخزون كافٍ والطلب طبيعي، فلا حاجة لأي إجراء الآن."),
)


@dataclass(frozen=True)
class Measures:
    """Numbers the conditions are computed from (shown to the user in the explanation)."""

    forecast: float
    low_limit: float
    days_of_cover: float
    cover_limit: float
    order_qty: int
    order_value: float  # incl. VAT


@dataclass(frozen=True)
class Decision:
    """The result for one product: condition values, the rule that fired and its actions."""

    product: ProductInput
    policy: Policy
    measures: Measures
    values: dict[str, bool] = field(default_factory=dict)
    rule: Rule | None = None

    @property
    def actions(self) -> tuple[Action, ...]:
        return tuple(ACTION_BY_CODE[c] for c in self.rule.actions) if self.rule else ()

    @property
    def headline(self) -> Action:
        """The main action (the first one of the rule)."""
        return self.actions[0]

    @property
    def orders(self) -> bool:
        return any(a.code in ("A1", "A2") for a in self.actions)


def days_of_cover(forecast: float, daily_demand: float) -> float:
    """How many days the forecast stock lasts at the current demand (inf with no demand)."""
    if daily_demand <= 0:
        return math.inf
    return max(forecast, 0.0) / daily_demand


def order_quantity(p: ProductInput) -> int:
    """Units to order to bring the forecast up to the maximum level (whole units, at least 0)."""
    return max(math.ceil(p.reorder_max - p.forecast), 0)


def measure(p: ProductInput, policy: Policy) -> Measures:
    """Compute every number the conditions need."""
    qty = order_quantity(p)
    return Measures(
        forecast=p.forecast,
        low_limit=p.reorder_min * (1 + policy.low_stock_margin),
        days_of_cover=days_of_cover(p.forecast, p.daily_demand),
        cover_limit=p.lead_time_days + policy.safety_days,
        order_qty=qty,
        order_value=round(qty * p.unit_price * (1 + VAT_RATE), 2),
    )


def evaluate_conditions(p: ProductInput, policy: Policy, m: Measures) -> dict[str, bool]:
    """Answer C1..C4 with yes (True) or no (False)."""
    return {
        "C1": m.forecast <= m.low_limit,
        "C2": m.days_of_cover <= m.cover_limit,
        "C3": m.days_of_cover > policy.slow_cover_days and p.trend_pct <= policy.falling_trend_pct,
        "C4": m.order_value > policy.approval_threshold_sar,
    }


def find_rule(values: dict[str, bool]) -> Rule:
    """The one rule of the simplified table that matches (the table is complete and exclusive)."""
    matches = [r for r in RULES if r.matches(values)]
    if len(matches) != 1:
        raise ValueError(f"decision table must match exactly one rule, got {len(matches)}")
    return matches[0]


def validate(p: ProductInput, policy: Policy | None = None) -> list[str]:
    """Arabic messages for impossible inputs; empty when the input is fine."""
    errors: list[str] = []
    numbers = (p.on_hand, p.incoming, p.reorder_min, p.reorder_max, p.daily_demand,
               p.lead_time_days, p.unit_price)
    if any(v < 0 for v in numbers):
        errors.append("لا يمكن أن تكون الكميات أو الأسعار أو المدد سالبة.")
    if p.reorder_max <= p.reorder_min:
        errors.append("يجب أن يكون الحد الأعلى أكبر من الحد الأدنى.")
    elif p.reorder_max <= p.reorder_min * (1 + (policy or Policy()).low_stock_margin):
        errors.append("الحد الأعلى قريب جدًا من الحد الأدنى: اجعله أكبر من الحد الأدنى مع هامش الأمان.")
    return errors


def decide(p: ProductInput, policy: Policy | None = None) -> Decision:
    """Run the logical model for one product."""
    policy = policy or Policy()
    m = measure(p, policy)
    values = evaluate_conditions(p, policy, m)
    return Decision(product=p, policy=policy, measures=m, values=values, rule=find_rule(values))
