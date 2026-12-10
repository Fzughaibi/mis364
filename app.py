"""Mizan (ميزان) personal-finance decision platform: Streamlit entry point.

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
from decision.model import Applicant, Decision, Policy, decide, validate  # noqa: E402
from decision.samples import sample_applicants  # noqa: E402
from decision.tree import to_dot  # noqa: E402
from ui import render  # noqa: E402

MANUAL = "✍️ طلب جديد (إدخال يدوي)"

STRUCTURED_ENGLISH = """\
FOR EACH application DO
    installment = amount * (1 + profit_rate * term / 12) / term
    dbr         = (obligations + installment) / salary * 100
    cap         = 25% IF retired ELSE 33.33%
    IF credit_score < 600 OR has_default                      -- C2 = N
        reject (A4)
    ELSE IF dbr <= cap                                         -- C1 = Y
        IF service_months >= 12 OR retired                     -- C3 = Y
            approve (A1)
            IF amount > 150000 THEN send to credit committee (A3)   -- C4
        ELSE
            send to credit committee (A3)
    ELSE                                                       -- C1 = N
        IF service_months >= 12 OR retired                     -- C3 = Y
            offer the largest amount that fits the cap (A2)
            IF amount > 150000 THEN send to credit committee (A3)   -- C4
        ELSE
            reject (A4)
END FOR"""


def setup_page() -> None:
    icon = ROOT / "brand" / "mizan-icon-64.png"
    st.set_page_config(page_title="ميزان | قرار التمويل الشخصي", page_icon=str(icon) if icon.is_file() else "⚖️",
                       layout="wide")
    st.markdown(f"<style>{(ROOT / 'ui' / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    st.markdown(render.hero(), unsafe_allow_html=True)


def policy_sidebar() -> Policy:
    """Lender policy values; changing them changes the decisions (try it)."""
    with st.sidebar:
        st.header("⚙️ سياسة جهة التمويل")
        st.caption("القيم التي تقارن بها الشروط. غيّرها وشاهد كيف يتغير القرار.")
        return Policy(
            dbr_cap_employee=st.slider("حد نسبة الاستقطاع للموظف (%)", 20.0, 45.0, 33.33, 0.01),
            dbr_cap_retired=st.slider("حد نسبة الاستقطاع للمتقاعد (%)", 15.0, 35.0, 25.0, 0.5),
            min_credit_score=st.slider("أدنى درجة ائتمانية مقبولة", 300, 900, 600, 10),
            min_service_months=st.slider("أدنى مدة خدمة (شهر)", 0, 36, 12, 1),
            committee_threshold=float(st.number_input("صلاحية الموظف: أكبر مبلغ دون لجنة (ريال)", 0, 1_000_000, 150_000, 10_000)),
            annual_profit_rate=st.slider("نسبة الربح السنوية الثابتة (%)", 0.0, 10.0, 4.0, 0.25),
        )


def applicant_form(samples: dict[str, Applicant]) -> Applicant:
    """Pick a sample applicant or type a new application; every field can be edited."""
    names = {f"{code} · {a.name}": code for code, a in samples.items()}
    choice = st.selectbox("اختر طلبًا من الأمثلة أو أدخل طلبًا جديدًا", [MANUAL, *names], index=1)
    base = samples.get(names.get(choice, ""), Applicant("متقدم جديد", 10_000, 0, 50_000, 60, 650, False, 24))
    key = names.get(choice, "manual")
    c1, c2, c3 = st.columns(3)
    name = c1.text_input("اسم المتقدم", base.name, key=f"nm-{key}")
    salary = c1.number_input("الراتب الشهري أو المعاش (ريال)", 0.0, value=float(base.salary), step=500.0, key=f"sl-{key}")
    obligations = c1.number_input("الأقساط الشهرية الحالية (ريال)", 0.0, value=float(base.obligations), step=100.0, key=f"ob-{key}")
    amount = c2.number_input("مبلغ التمويل المطلوب (ريال)", 0.0, value=float(base.amount), step=5_000.0, key=f"am-{key}")
    term = c2.slider("مدة التمويل (شهر)", 6, 60, int(base.term_months), 6, key=f"tm-{key}")
    retired = c2.toggle("متقاعد", base.retired, key=f"rt-{key}")
    score = c3.slider("الدرجة الائتمانية", 300, 900, int(base.credit_score), 10, key=f"sc-{key}")
    default = c3.toggle("يوجد تعثر قائم في السجل الائتماني", base.has_default, key=f"df-{key}")
    service = c3.number_input("مدة الخدمة لدى جهة العمل الحالية (شهر)", 0, 600, int(base.service_months), 1,
                              key=f"sv-{key}", disabled=retired)
    return Applicant(name, salary, obligations, amount, int(term), int(score), default, int(service), retired)


def show_explanation(d: Decision) -> None:
    """XAI: why this decision, from the conditions and rules only."""
    st.markdown("#### 1) الشروط وقيمها")
    st.markdown(render.conditions_table(d), unsafe_allow_html=True)
    st.markdown(f"#### 2) القاعدة التي انطبقت: رقم {d.rule.number}")
    st.code(explain.structured_english(d), language=None)
    st.caption("، ".join(f"{a.code} = {a.label}" for a in d.actions))
    st.markdown(render.simplified_table(d.rule.number), unsafe_allow_html=True)
    st.markdown("#### 3) مسار القرار في الشجرة")
    st.graphviz_chart(to_dot(d), width="stretch")
    st.markdown("#### 4) ما الذي يغيّر القرار؟")
    for line in explain.counterfactuals(d):
        st.markdown(f"- {line}")


def decision_tab(samples: dict[str, Applicant], policy: Policy) -> None:
    applicant = applicant_form(samples)
    errors = validate(applicant, policy)
    if errors:
        for e in errors:
            st.error(e)
        return
    d = decide(applicant, policy)
    st.markdown(render.decision_card(d), unsafe_allow_html=True)
    if st.toggle("🔍 لماذا هذا القرار؟ (شرح القرار)", key="why"):
        show_explanation(d)


def tree_tab() -> None:
    st.markdown("الجذر هو السجل الائتماني (C2) لأنه شرط إقصائي، ثم نسبة الاستقطاع (C1)، ثم الاستقرار الوظيفي (C3)، "
                "ثم مبلغ التمويل (C4) في فروع القبول. كل ورقة هي قاعدة من جدول القرار المختصر.")
    st.graphviz_chart(to_dot(), width="stretch")


def table_tab() -> None:
    st.markdown("**جدول القرار المختصر (7 قواعد).** الرمز «—» يعني أن الشرط لا يغيّر القرار، و«✕» تعني تنفيذ الإجراء.")
    st.markdown(render.simplified_table(), unsafe_allow_html=True)
    st.markdown("**الجدول الكامل (2⁴ = 16 حالة)** وكل حالة والقاعدة المختصرة التي اندمجت فيها. "
                "كل حالة تقع تحت قاعدة واحدة فقط، فالجدول كامل وغير متعارض.")
    st.markdown(render.full_table_html(), unsafe_allow_html=True)


def batch_tab(samples: dict[str, Applicant], policy: Policy) -> None:
    rows = [(code, decide(a, policy)) for code, a in samples.items()]
    tones = [render.verdict_tone(d) for _, d in rows]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("مقبول", tones.count("approve"))
    c2.metric("مقبول بمبلغ أقل", tones.count("reduce"))
    c3.metric("بانتظار اللجنة", tones.count("committee"))
    c4.metric("مرفوض", tones.count("reject"))
    st.markdown(render.batch_table(rows), unsafe_allow_html=True)


def about_tab() -> None:
    st.markdown("""
**المشكلة:** جهة تمويل تستقبل طلبات تمويل شخصي كثيرة. قرار القبول يدوي ويعتمد على تقدير الموظف،
فقد يُقبل طلب يتجاوز قدرة العميل على السداد، أو يُرفض عميل مؤهل، ولا يُكتب سبب القرار بوضوح.

**القرار المطلوب لكل طلب:** الموافقة، أو عرض مبلغ أقل، أو رفع الطلب للجنة الائتمان، أو الرفض.

**كيف يعمل النظام:** قائم على القواعد فقط (شروط وقواعد مكتوبة مسبقًا)، فنفس المدخلات تعطي نفس القرار،
ويُشرح كل قرار بالشروط والقاعدة التي انطبقت (XAI). حدود نسبة الاستقطاع (33.33% للموظف و25% للمتقاعد) ومدة
التمويل (حتى 60 شهرًا) من مبادئ التمويل المسؤول للأفراد الصادرة عن البنك المركزي السعودي.

**الوصف بالإنجليزية المهيكلة (Structured English):**""")
    st.code(STRUCTURED_ENGLISH, language=None)
    st.caption("الأمثلة كلها لأشخاص افتراضيين، والمنصة لأغراض تعليمية ولا تمثل قرارًا ائتمانيًا حقيقيًا.")


def main() -> None:
    setup_page()
    policy = policy_sidebar()
    samples = sample_applicants()
    tabs = st.tabs(["🧭 اتخاذ القرار", "🌳 شجرة القرار", "📋 جدول القرار", "👥 كل الطلبات", "ℹ️ عن النظام"])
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
