"""Midrar (مدرار) reorder decision platform: Streamlit entry point.

Run from the project folder:  streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from decision import explain  # noqa: E402
from decision.model import Decision, Policy, ProductInput, decide, validate  # noqa: E402
from decision.samples import sample_products, supplier_of  # noqa: E402
from decision.tree import to_dot  # noqa: E402
from ui import render  # noqa: E402

MANUAL = "✍️ إدخال يدوي (منتج جديد)"

STRUCTURED_ENGLISH = """\
FOR EACH product DO
    forecast      = on_hand + incoming
    days_of_cover = forecast ÷ daily_demand
    order_qty     = reorder_max − forecast
    order_value   = order_qty × unit_price × 1.15
    IF forecast ≤ reorder_min × (1 + margin)                       -- C1
        IF days_of_cover ≤ lead_time + safety_days                 -- C2
            urgent reorder (A1)
        ELSE
            normal reorder (A2)
        IF order_value > approval_threshold THEN send to manager (A4)   -- C4
    ELSE IF days_of_cover ≤ lead_time + safety_days                -- C2
        normal reorder (A2) AND review reorder_min (A3)
        IF order_value > approval_threshold THEN send to manager (A4)   -- C4
    ELSE IF days_of_cover > slow_cover_days AND trend ≤ falling_trend   -- C3
        clear the product: promotion or discount (A6)
    ELSE
        no order now (A5)
END FOR"""


def setup_page() -> None:
    icon = ROOT / "brand" / "midrar-app-icon-64.png"
    st.set_page_config(page_title="مدرار | منصة قرار إعادة الطلب", page_icon=str(icon) if icon.is_file() else "📦",
                       layout="wide")
    st.markdown(f"<style>{(ROOT / 'ui' / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    st.markdown(render.hero(), unsafe_allow_html=True)


def policy_sidebar() -> Policy:
    """Company policy values; changing them changes the decisions (try it)."""
    with st.sidebar:
        st.header("⚙️ سياسة الشركة")
        st.caption("القيم التي تقارن بها الشروط. غيّرها وشاهد كيف يتغير القرار.")
        return Policy(
            low_stock_margin=st.slider("هامش الأمان فوق الحد الأدنى (%)", 0, 50, 10, 5) / 100,
            safety_days=st.slider("أيام الأمان فوق مدة التوريد", 0, 14, 3),
            slow_cover_days=st.slider("حد الركود (أيام تغطية)", 15, 120, 45, 5),
            falling_trend_pct=st.slider("الطلب متناقص عند تغير أقل من أو يساوي (%)", -50, 0, -10, 5),
            approval_threshold_sar=st.number_input("حد الموافقة البشرية (ريال شامل الضريبة)", 0, 100_000, 5000, 500),
        )


def product_form(samples: dict[str, ProductInput]) -> ProductInput:
    """Pick a sample product or type a new one; every field can be edited."""
    names = {f"{code} · {p.name}": code for code, p in samples.items()}
    choice = st.selectbox("اختر منتجًا من بيانات الموزع (القصيم) أو أدخل منتجًا جديدًا", [MANUAL, *names], index=6)
    base = samples.get(names.get(choice, ""), ProductInput("منتج جديد", 50, 0, 100, 400, 10, 0, 3, 10.0))
    key = names.get(choice, "manual")
    c1, c2, c3 = st.columns(3)
    name = c1.text_input("اسم المنتج", base.name, key=f"name-{key}")
    on_hand = c1.number_input("الكمية في المستودع", 0.0, value=float(base.on_hand), step=5.0, key=f"oh-{key}")
    incoming = c1.number_input("كمية قادمة في طلبات مؤكدة", 0.0, value=float(base.incoming), step=5.0, key=f"in-{key}")
    rmin = c2.number_input("الحد الأدنى للمخزون", 0.0, value=float(base.reorder_min), step=5.0, key=f"mn-{key}")
    rmax = c2.number_input("الحد الأعلى للمخزون", 0.0, value=float(base.reorder_max), step=5.0, key=f"mx-{key}")
    demand = c2.number_input("متوسط المبيعات اليومية (آخر 28 يومًا)", 0.0, value=float(base.daily_demand), step=1.0, key=f"dd-{key}")
    trend = c3.number_input("تغير الطلب خلال 28 يومًا (%)", -100.0, 300.0, float(base.trend_pct), 5.0, key=f"tr-{key}")
    lead = c3.number_input("مدة التوريد (أيام)", 0.0, value=float(base.lead_time_days), step=1.0, key=f"lt-{key}")
    price = c3.number_input("سعر الوحدة من المورد قبل الضريبة (ريال)", 0.0, value=float(base.unit_price), step=0.5, key=f"pr-{key}")
    if key != "manual":
        st.caption(f"المورد الرئيسي لهذا المنتج في البيانات: {supplier_of(key)}")
    return ProductInput(name, on_hand, incoming, rmin, rmax, demand, trend, lead, price)


def show_explanation(d: Decision) -> None:
    """XAI: why this decision, from the conditions and rules only."""
    st.markdown("#### 1) الشروط وقيمها")
    st.markdown(render.conditions_table(d), unsafe_allow_html=True)
    st.markdown(f"#### 2) القاعدة التي انطبقت: رقم {d.rule.number}")
    st.code(explain.structured_english(d), language=None)
    st.caption("، ".join(f"{a.code} = {a.label}" for a in d.actions))
    st.markdown(render.simplified_table(d.rule.number), unsafe_allow_html=True)
    st.markdown("#### 3) مسار القرار في الشجرة")
    st.graphviz_chart(to_dot(d), use_container_width=True)
    st.markdown("#### 4) ما الذي يغيّر القرار؟")
    for line in explain.counterfactuals(d):
        st.markdown(f"- {line}")


def decision_tab(samples: dict[str, ProductInput], policy: Policy) -> None:
    product = product_form(samples)
    errors = validate(product, policy)
    if errors:
        for e in errors:
            st.error(e)
        return
    d = decide(product, policy)
    st.markdown(render.decision_card(d), unsafe_allow_html=True)
    if st.toggle("🔍 لماذا هذا القرار؟ (شرح القرار)", key="why"):
        show_explanation(d)


def tree_tab() -> None:
    st.markdown("الشرط الأهم (C1) في الجذر، ثم C2، ثم C4 في فروع الطلب أو C3 في فرع عدم الطلب. "
                "كل ورقة هي قاعدة من جدول القرار المختصر.")
    st.graphviz_chart(to_dot(), use_container_width=True)


def table_tab() -> None:
    st.markdown("**جدول القرار المختصر (8 قواعد).** الرمز «—» يعني أن الشرط لا يغيّر القرار، و«✕» تعني تنفيذ الإجراء.")
    st.markdown(render.simplified_table(), unsafe_allow_html=True)
    st.markdown("**الجدول الكامل (2⁴ = 16 حالة)** وكل حالة والقاعدة المختصرة التي اندمجت فيها. "
                "كل حالة تقع تحت قاعدة واحدة فقط، فالجدول كامل وغير متعارض.")
    st.markdown(render.full_table_html(), unsafe_allow_html=True)


def batch_tab(samples: dict[str, ProductInput], policy: Policy) -> None:
    rows = [(code, decide(p, policy)) for code, p in samples.items()]
    ordered = [d for _, d in rows if d.orders]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("منتجات تحتاج طلبًا", len(ordered))
    c2.metric("تحتاج موافقة المدير", sum(any(a.code == "A4" for a in d.actions) for _, d in rows))
    c3.metric("مقترحة للتصفية", sum(d.headline.code == "A6" for _, d in rows))
    c4.metric("قيمة الطلبات (ريال)", explain.money(sum(d.measures.order_value for d in ordered)))
    st.markdown(render.batch_table(rows), unsafe_allow_html=True)


def about_tab() -> None:
    st.markdown("""
**المشكلة:** موزع مواد غذائية في القصيم يتابع 30 منتجًا. قرار إعادة الطلب يدوي، فقد ينفد منتج سريع البيع
أو يتكدس منتج راكد، وقد يصدر أمر شراء كبير دون مراجعة.

**القرار المطلوب لكل منتج:** إعادة طلب (عاجلة أو عادية)، أو لا حاجة للطلب، أو تصفية المنتج،
مع رفع الطلبات الكبيرة لموافقة المدير.

**كيف يعمل النظام:** النظام قائم على القواعد فقط (بدون نموذج ذكاء اصطناعي داخل القرار)،
فالقرار نفسه يتكرر لنفس المدخلات، ويمكن شرح كل قرار بالشروط والقاعدة التي انطبقت (XAI).

**الوصف بالإنجليزية المهيكلة (Structured English):**""")
    st.code(STRUCTURED_ENGLISH, language=None)


def main() -> None:
    setup_page()
    policy = policy_sidebar()
    samples = sample_products()
    tabs = st.tabs(["🧭 اتخاذ القرار", "🌳 شجرة القرار", "📋 جدول القرار", "📦 كل المنتجات", "ℹ️ عن النظام"])
    with tabs[0]:
        decision_tab(samples, policy)
    with tabs[1]:
        tree_tab()
    with tabs[2]:
        table_tab()
    with tabs[3]:
        batch_tab(samples, policy)
    with tabs[4]:
        about_tab()


main()
