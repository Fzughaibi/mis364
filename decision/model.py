"""The personal-finance decision model: inputs, policy, the four conditions, the actions and the rules.

This is the logical model of the case study (course Ch7). It is pure, rule-based code: the same
inputs always give the same decision, and every decision names the rule of the decision table
that produced it, so it can be explained (XAI).

Regulatory figures (SAMA Responsible Lending Principles for Individual Customers): monthly
installments deducted from salary must not exceed 33.33% of the salary for employees and 25% for
retirees (Art. 15-17), and the term must not exceed 60 months (Art. 18).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Policy:
    """Lender policy values the rules compare against (editable in the app's sidebar)."""

    dbr_cap_employee: float = 33.33       # % of salary, SAMA
    dbr_cap_retired: float = 25.0         # % of pension, SAMA
    min_credit_score: int = 600           # credit bureau score, 300-900
    min_service_months: int = 12          # months with the current employer
    committee_threshold: float = 150_000  # SAR; larger requests go to the credit committee
    annual_profit_rate: float = 4.0       # flat annual profit rate, %
    max_term_months: int = 60             # SAMA
    min_amount: float = 5_000             # smallest finance the lender grants


@dataclass(frozen=True)
class Applicant:
    """What the user enters (or picks from the sample applicants) for one application."""

    name: str
    salary: float           # monthly salary or pension, SAR
    obligations: float      # current monthly installments, SAR
    amount: float           # requested finance amount, SAR
    term_months: int        # requested term
    credit_score: int       # credit bureau score, 300-900
    has_default: bool       # an unpaid overdue debt on the credit report now
    service_months: int     # months with the current employer
    retired: bool = False   # retirees: pension income, the service condition does not apply


@dataclass(frozen=True)
class Condition:
    code: str
    question: str  # Arabic, phrased as a yes/no question


@dataclass(frozen=True)
class Action:
    code: str
    label: str
    tone: str  # colour in the app: approve, reduce, committee, reject


CONDITIONS: tuple[Condition, ...] = (
    Condition("C1", "هل نسبة الاستقطاع بعد القسط الجديد ضمن الحد المسموح؟"),
    Condition("C2", "هل السجل الائتماني سليم؟ (الدرجة الائتمانية ≥ الحد ولا يوجد تعثر قائم)"),
    Condition("C3", "هل الاستقرار الوظيفي كافٍ؟ (مدة الخدمة ≥ الحد، أو العميل متقاعد)"),
    Condition("C4", "هل مبلغ التمويل المطلوب أكبر من صلاحية الموظف؟"),
)

ACTIONS: tuple[Action, ...] = (
    Action("A1", "الموافقة على التمويل", "approve"),
    Action("A2", "عرض مبلغ أقل يناسب نسبة الاستقطاع", "reduce"),
    Action("A3", "رفع الطلب للجنة الائتمان", "committee"),
    Action("A4", "رفض الطلب", "reject"),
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
    Rule(1, ("Y", "Y", "Y", "N"), ("A1",),
         "القسط ضمن الحد، والسجل الائتماني سليم، والعمل مستقر، والمبلغ ضمن صلاحية الموظف."),
    Rule(2, ("Y", "Y", "Y", "Y"), ("A1", "A3"),
         "الطلب يستوفي كل الشروط، لكن المبلغ كبير فيحتاج اعتماد لجنة الائتمان."),
    Rule(3, ("N", "Y", "Y", "N"), ("A2",),
         "العميل مؤهل، لكن القسط يتجاوز نسبة الاستقطاع، فيُعرض عليه أكبر مبلغ يناسب دخله."),
    Rule(4, ("N", "Y", "Y", "Y"), ("A2", "A3"),
         "العميل مؤهل والقسط يتجاوز النسبة، والطلب كبير، فيُعرض مبلغ أقل بعد اعتماد اللجنة."),
    Rule(5, ("Y", "Y", "N", "-"), ("A3",),
         "القدرة على السداد والسجل سليمان، لكن مدة الخدمة قصيرة، فيحتاج الطلب تقدير لجنة الائتمان."),
    Rule(6, ("N", "Y", "N", "-"), ("A4",),
         "القسط يتجاوز نسبة الاستقطاع ومدة الخدمة قصيرة، فالمخاطرة عالية."),
    Rule(7, ("-", "N", "-", "-"), ("A4",),
         "السجل الائتماني غير سليم (درجة منخفضة أو تعثر قائم)، وهذا شرط إقصائي."),
)


@dataclass(frozen=True)
class Measures:
    """Numbers the conditions are computed from (shown to the user in the explanation)."""

    installment: float      # new monthly installment
    total_repayment: float
    dbr: float              # % of salary: (obligations + installment) / salary
    dbr_cap: float          # % allowed for this applicant
    max_installment: float  # room left under the cap
    max_amount: float       # largest amount that fits the cap for the same term (rounded down to 1,000)


@dataclass(frozen=True)
class Decision:
    """The result for one application: condition values, the rule that fired and its actions."""

    applicant: Applicant
    policy: Policy
    measures: Measures
    values: dict[str, bool] = field(default_factory=dict)
    rule: Rule | None = None

    @property
    def actions(self) -> tuple[Action, ...]:
        return tuple(ACTION_BY_CODE[c] for c in self.rule.actions) if self.rule else ()

    @property
    def headline(self) -> Action:
        return self.actions[0]

    @property
    def offered_amount(self) -> float:
        """The amount the decision offers: requested (A1), reduced (A2) or 0."""
        codes = self.rule.actions
        if "A1" in codes:
            return self.applicant.amount
        if "A2" in codes:
            return self.measures.max_amount
        return 0.0

    @property
    def offer_below_minimum(self) -> bool:
        """A reduced offer smaller than the lender's minimum: in practice the request fails."""
        return "A2" in self.rule.actions and self.measures.max_amount < self.policy.min_amount


def repayment_factor(policy: Policy, term_months: int) -> float:
    """Total repaid per riyal financed with a flat annual profit rate."""
    return 1 + policy.annual_profit_rate / 100 * term_months / 12


def measure(a: Applicant, policy: Policy) -> Measures:
    """Compute every number the conditions need."""
    factor = repayment_factor(policy, a.term_months)
    total = a.amount * factor
    installment = total / a.term_months
    cap = policy.dbr_cap_retired if a.retired else policy.dbr_cap_employee
    room = max(cap / 100 * a.salary - a.obligations, 0.0)
    max_amount = math.floor(room * a.term_months / factor / 1000) * 1000
    return Measures(
        installment=round(installment, 2),
        total_repayment=round(total, 2),
        dbr=round((a.obligations + installment) / a.salary * 100, 2),
        dbr_cap=cap,
        max_installment=round(room, 2),
        max_amount=float(max_amount),
    )


def evaluate_conditions(a: Applicant, policy: Policy, m: Measures) -> dict[str, bool]:
    """Answer C1..C4 with yes (True) or no (False)."""
    return {
        "C1": m.dbr <= m.dbr_cap,
        "C2": a.credit_score >= policy.min_credit_score and not a.has_default,
        "C3": a.retired or a.service_months >= policy.min_service_months,
        "C4": a.amount > policy.committee_threshold,
    }


def find_rule(values: dict[str, bool]) -> Rule:
    """The one rule of the simplified table that matches (the table is complete and exclusive)."""
    matches = [r for r in RULES if r.matches(values)]
    if len(matches) != 1:
        raise ValueError(f"decision table must match exactly one rule, got {len(matches)}")
    return matches[0]


def validate(a: Applicant, policy: Policy | None = None) -> list[str]:
    """Arabic messages for impossible inputs; empty when the input is fine."""
    policy = policy or Policy()
    errors: list[str] = []
    if a.salary <= 0:
        errors.append("يجب أن يكون الراتب أكبر من صفر.")
    if a.obligations < 0 or a.amount <= 0:
        errors.append("الالتزامات لا تكون سالبة، ومبلغ التمويل يجب أن يكون أكبر من صفر.")
    if not 1 <= a.term_months <= policy.max_term_months:
        errors.append(f"مدة التمويل يجب أن تكون بين 1 و{policy.max_term_months} شهرًا (تعليمات البنك المركزي السعودي).")
    if not 300 <= a.credit_score <= 900:
        errors.append("الدرجة الائتمانية يجب أن تكون بين 300 و900.")
    if a.service_months < 0:
        errors.append("مدة الخدمة لا تكون سالبة.")
    return errors


def decide(a: Applicant, policy: Policy | None = None) -> Decision:
    """Run the logical model for one application."""
    policy = policy or Policy()
    m = measure(a, policy)
    values = evaluate_conditions(a, policy, m)
    return Decision(applicant=a, policy=policy, measures=m, values=values, rule=find_rule(values))
