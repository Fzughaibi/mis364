"""HTML pieces for the app (RTL tables and cards). No Streamlit here; everything is escaped."""

from __future__ import annotations

import base64
from functools import lru_cache
from html import escape
from pathlib import Path

from decision import explain
from decision.model import ACTIONS, CONDITIONS, RULES, Decision
from decision.table import full_table

BRAND_DIR = Path(__file__).resolve().parents[1] / "brand"

YN = {"Y": "نعم", "N": "لا", "-": "—"}


def esc(text: object) -> str:
    return escape(str(text))


@lru_cache(maxsize=None)
def svg_uri(name: str) -> str:
    path = BRAND_DIR / name
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode() if path.is_file() else ""


def hero() -> str:
    logo, rain = svg_uri("midrar-logo-horizontal-inverse.svg"), svg_uri("midrar-rain-pattern.svg")
    mark = f'<img class="hero-logo" src="{logo}" alt="مدرار">' if logo else "<h1>مدرار</h1>"
    return (f'<div class="hero"><div class="hero-rain" style="background-image:url(\'{rain}\')"></div>'
            f'<div class="hero-text">{mark}<p class="hero-tagline">منصة قرار إعادة طلب المخزون</p>'
            '<p>نموذج منطقي (شجرة قرار + جدول قرار) يقرر لكل منتج: إعادة طلب، أو لا، أو تصفية، '
            'ويشرح سبب قراره.</p></div></div>')


def decision_card(d: Decision) -> str:
    """The big result card: main action, extra actions, quantity and value."""
    tone = d.headline.tone
    extra = "".join(f'<span class="pill {a.tone}">{esc(a.label)}</span>' for a in d.actions[1:])
    stats = (f'<div class="stats"><div><b>{explain.fmt(d.measures.order_qty)}</b><span>الكمية المقترحة</span></div>'
             f'<div><b>{explain.money(d.measures.order_value)}</b><span>القيمة شاملة الضريبة (ريال)</span></div>'
             f'<div><b>{explain.fmt(d.measures.days_of_cover)}</b><span>أيام التغطية</span></div></div>'
             if d.orders else
             f'<div class="stats"><div><b>{explain.fmt(d.measures.days_of_cover)}</b><span>أيام التغطية</span></div>'
             f'<div><b>{explain.fmt(d.measures.forecast)}</b><span>المخزون المتوقع</span></div></div>')
    return (f'<div class="result {tone}"><div class="result-head"><span class="rule-no">القاعدة {d.rule.number}</span>'
            f'<span class="result-title">{esc(d.headline.label)}</span>{extra}</div><p>{esc(d.rule.reason)}</p>{stats}</div>')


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
    """The simplified decision table (8 rules); the fired rule's column is highlighted."""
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
    """Every sample product with its decision."""
    head = ("<tr><th>الرمز</th><th>المنتج</th><th>المخزون المتوقع</th><th>الحد الأدنى</th><th>أيام التغطية</th>"
            "<th>القاعدة</th><th>القرار</th><th>الكمية</th><th>القيمة (ريال)</th></tr>")
    body = []
    for code, d in rows:
        actions = "".join(f'<span class="pill {a.tone}">{esc(a.label)}</span>' for a in d.actions)
        qty = explain.fmt(d.measures.order_qty) if d.orders else "—"
        value = explain.money(d.measures.order_value) if d.orders else "—"
        body.append(f"<tr><td><bdi>{esc(code)}</bdi></td><td>{esc(d.product.name)}</td>"
                    f"<td class='num'>{explain.fmt(d.measures.forecast)}</td><td class='num'>{explain.fmt(d.product.reorder_min)}</td>"
                    f"<td class='num'>{explain.fmt(d.measures.days_of_cover)}</td><td class='num'>{d.rule.number}</td>"
                    f"<td>{actions}</td><td class='num'>{qty}</td><td class='num'>{value}</td></tr>")
    return f'<div class="table-wrap"><table class="grid">{head}{"".join(body)}</table></div>'
