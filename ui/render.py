"""HTML pieces for the app (RTL cards and tables). No Streamlit here; everything is escaped."""

from __future__ import annotations

from functools import lru_cache
from html import escape
from pathlib import Path

from decision import explain
from decision.model import ACTIONS, CONDITIONS, RULES, Decision
from decision.table import full_table

BRAND_DIR = Path(__file__).resolve().parents[1] / "brand"
YN = {"Y": "نعم", "N": "لا", "-": "—"}
VERDICT = {"approve": "مقبول", "reduce": "مقبول بمبلغ أقل", "committee": "بانتظار لجنة الائتمان", "reject": "مرفوض"}


def esc(text: object) -> str:
    return escape(str(text))


@lru_cache(maxsize=None)
def mark_svg() -> str:
    path = BRAND_DIR / "mizan-mark.svg"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def hero() -> str:
    return (f'<div class="hero"><div class="hero-brand"><div class="mark">{mark_svg()}</div>'
            '<div><div class="wordmark">ميزان</div><div class="latin">MIZAN · Personal Finance Decisions</div></div></div>'
            '<div class="hero-text"><p class="tagline">قرار تمويل واضح، وسبب تقدر تقرأه.</p>'
            '<p>منصة قائمة على القواعد تقرر في طلب التمويل الشخصي (موافقة، مبلغ أقل، لجنة الائتمان، رفض) '
            'وتشرح كل قرار بالشروط التي انطبقت.</p></div></div>')


def verdict_tone(d: Decision) -> str:
    """The card colour: reject, committee (when the committee decides), reduce or approve."""
    codes = d.rule.actions
    if "A4" in codes:
        return "reject"
    if codes == ("A3",):
        return "committee"
    return "reduce" if "A2" in codes else "approve"


def _stats(d: Decision) -> str:
    m = d.measures
    items = [(explain.money(m.installment), "القسط الشهري للمبلغ المطلوب"),
             (f"{explain.fmt(m.dbr)}%", f"نسبة الاستقطاع (الحد {explain.fmt(m.dbr_cap)}%)"),
             (explain.money(d.offered_amount) if d.offered_amount else "—", "المبلغ المعروض (ريال)")]
    cells = "".join(f'<div><b>{v}</b><span>{esc(label)}</span></div>' for v, label in items)
    return f'<div class="stats">{cells}</div>'


def decision_card(d: Decision) -> str:
    """The big result card: verdict, actions, reason and key numbers."""
    tone = verdict_tone(d)
    pills = "".join(f'<span class="pill {a.tone}">{esc(a.label)}</span>' for a in d.actions)
    warn = ('<p class="warn">تنبيه: المبلغ الممكن أقل من الحد الأدنى للتمويل '
            f'({explain.money(d.policy.min_amount)} ريال)، فعمليًا لا يمكن تمويل العميل الآن.</p>'
            if d.offer_below_minimum else "")
    return (f'<div class="result {tone}"><div class="result-head"><span class="verdict">{VERDICT[tone]}</span>'
            f'<span class="rule-no">القاعدة {d.rule.number}</span></div>'
            f'<div class="pills">{pills}</div><p class="reason">{esc(d.rule.reason)}</p>{warn}{_stats(d)}</div>')


def conditions_table(d: Decision) -> str:
    """XAI: each condition, its numbers, the answer and whether it mattered."""
    rows = []
    for line in explain.condition_lines(d):
        answer = f'<span class="pill {"yes" if line.answer else "no"}">{"نعم" if line.answer else "لا"}</span>'
        used = "أثّر في القرار" if line.mattered else "لا يؤثر في هذه القاعدة (—)"
        cls = "" if line.mattered else ' class="muted"'
        rows.append(f"<tr{cls}><td><b>{line.code}</b></td><td>{esc(line.question)}</td>"
                    f"<td>{esc(line.evidence)}</td><td>{answer}</td><td>{used}</td></tr>")
    head = "<tr><th>الشرط</th><th>السؤال</th><th>الأرقام</th><th>الإجابة</th><th>دوره</th></tr>"
    return f'<div class="table-wrap"><table class="grid">{head}{"".join(rows)}</table></div>'


def _header_row(labels: list[str], active: int | None) -> str:
    cells = "".join(f'<th class="{"on" if i == active else ""}">{esc(l)}</th>' for i, l in enumerate(labels, 1))
    return f"<tr><th class='stub'>القواعد</th>{cells}</tr>"


def _section_row(title: str, span: int) -> str:
    return f'<tr class="section"><td colspan="{span + 1}">{esc(title)}</td></tr>'


def simplified_table(active_rule: int | None = None) -> str:
    """The simplified decision table; the fired rule's column is highlighted."""
    n = len(RULES)
    rows = [_header_row([str(r.number) for r in RULES], active_rule), _section_row("الشروط (Conditions)", n)]
    for i, c in enumerate(CONDITIONS):
        cells = "".join(f'<td class="{"on" if r.number == active_rule else ""}">{YN[r.pattern[i]]}</td>' for r in RULES)
        rows.append(f"<tr><td class='stub'><b>{c.code}</b> {esc(c.question)}</td>{cells}</tr>")
    rows.append(_section_row("الإجراءات (Actions)", n))
    for a in ACTIONS:
        cells = "".join(f'<td class="{"on" if r.number == active_rule else ""}">{"✕" if a.code in r.actions else ""}</td>'
                        for r in RULES)
        rows.append(f"<tr><td class='stub'><b>{a.code}</b> {esc(a.label)}</td>{cells}</tr>")
    return f'<div class="table-wrap"><table class="grid dt">{"".join(rows)}</table></div>'


def full_table_html() -> str:
    """The full table: all 16 yes/no combinations and the simplified rule each falls under."""
    cols = full_table()
    rows = [_header_row([str(c.number) for c in cols], None), _section_row("الشروط", len(cols))]
    for i, c in enumerate(CONDITIONS):
        rows.append(f"<tr><td class='stub'><b>{c.code}</b></td>{''.join(f'<td>{YN[col.pattern[i]]}</td>' for col in cols)}</tr>")
    rows.append(_section_row("تندمج في القاعدة المختصرة رقم", len(cols)))
    rows.append(f"<tr><td class='stub'>القاعدة</td>{''.join(f'<td><b>{col.rule.number}</b></td>' for col in cols)}</tr>")
    return f'<div class="table-wrap"><table class="grid dt full">{"".join(rows)}</table></div>'


def batch_table(rows: list[tuple[str, Decision]]) -> str:
    """Every sample application with its decision."""
    head = ("<tr><th>الرقم</th><th>المتقدم</th><th>الراتب</th><th>المبلغ المطلوب</th><th>نسبة الاستقطاع</th>"
            "<th>الدرجة</th><th>القاعدة</th><th>القرار</th><th>المبلغ المعروض</th></tr>")
    body = []
    for code, d in rows:
        a = d.applicant
        actions = "".join(f'<span class="pill {x.tone}">{esc(x.label)}</span>' for x in d.actions)
        offer = explain.money(d.offered_amount) if d.offered_amount else "—"
        body.append(f"<tr><td><bdi>{esc(code)}</bdi></td><td>{esc(a.name)}</td><td class='num'>{explain.money(a.salary)}</td>"
                    f"<td class='num'>{explain.money(a.amount)}</td><td class='num'>{explain.fmt(d.measures.dbr)}%</td>"
                    f"<td class='num'>{a.credit_score}</td><td class='num'>{d.rule.number}</td>"
                    f"<td>{actions}</td><td class='num'>{offer}</td></tr>")
    return f'<div class="table-wrap"><table class="grid">{head}{"".join(body)}</table></div>'
