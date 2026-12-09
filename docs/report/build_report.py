"""Build the MIS364 case-study report: docs/report/report.html -> docs/report_mis364.pdf.

Run from the project root:  python3 docs/report/build_report.py
Needs: node + playwright (Chromium) and `npm install` in docs/report (for @viz-js/viz).
Tables, numbers and the decision tree come from the `decision` package, so the report and the
platform always agree.
"""

from __future__ import annotations

import subprocess
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from decision import explain  # noqa: E402
from decision.model import ACTIONS, CONDITIONS, RULES, Policy, decide  # noqa: E402
from decision.samples import sample_products  # noqa: E402
from decision.table import full_table  # noqa: E402
from decision.tree import to_dot  # noqa: E402

PLATFORM_URL = "https://mis364-jck7vcuaardzt7dpnit9nb.streamlit.app/"
REPO_URL = "https://github.com/Fzughaibi/mis364"
STUDENT = "فيصل الزغيبي"
STUDENT_ID = "421111496"
OUT_PDF = ROOT / "docs" / "report_mis364.pdf"
OUT_DOCX = ROOT / "docs" / "report_mis364.docx"
TREE: list[str] = [""]  # the tree figure: inline SVG for the PDF, a PNG for Word
YN = {"Y": "نعم", "N": "لا", "-": "—"}


def e(text: object) -> str:
    return escape(str(text))


# --- numbers from the model ----------------------------------------------------

def facts() -> dict[str, object]:
    samples = sample_products()
    decisions = {code: decide(p) for code, p in samples.items()}
    ordered = [d for d in decisions.values() if d.orders]
    return {
        "n": len(samples),
        "decisions": decisions,
        "ordered": len(ordered),
        "approval": sum(any(a.code == "A4" for a in d.actions) for d in decisions.values()),
        "clear": sum(d.headline.code == "A6" for d in decisions.values()),
        "none": sum(d.headline.code == "A5" for d in decisions.values()),
        "value": sum(d.measures.order_value for d in ordered),
    }


# --- HTML pieces -----------------------------------------------------------------

def simplified_table_html(active: int | None = None) -> str:
    head = "".join(f'<th class="c">{r.number}</th>' for r in RULES)
    rows = [f'<tr><th class="stub">القواعد</th>{head}</tr>',
            f'<tr class="sec"><td colspan="{len(RULES) + 1}" class="stub">الشروط (Conditions)</td></tr>']
    for i, c in enumerate(CONDITIONS):
        cells = "".join(f'<td class="{"on" if r.number == active else ""}">{YN[r.pattern[i]]}</td>' for r in RULES)
        rows.append(f'<tr><td class="stub"><b>{c.code}</b> {e(c.question)}</td>{cells}</tr>')
    rows.append(f'<tr class="sec"><td colspan="{len(RULES) + 1}" class="stub">الإجراءات (Actions)</td></tr>')
    for a in ACTIONS:
        cells = "".join(f'<td class="{"on" if r.number == active else ""}">{"✕" if a.code in r.actions else ""}</td>'
                        for r in RULES)
        rows.append(f'<tr><td class="stub"><b>{a.code}</b> {e(a.label)}</td>{cells}</tr>')
    return f'<table class="dt"><caption>جدول (5): جدول القرار المختصر</caption>{"".join(rows)}</table>'


def full_table_html() -> str:
    cols = full_table()
    head = "".join(f'<th class="c">{c.number}</th>' for c in cols)
    rows = [f'<tr><th class="stub">الحالة</th>{head}</tr>']
    for i, c in enumerate(CONDITIONS):
        rows.append(f'<tr><td class="stub"><b>{c.code}</b></td>{"".join(f"<td>{YN[col.pattern[i]]}</td>" for col in cols)}</tr>')
    rows.append(f'<tr class="sec"><td class="stub">الإجراءات</td><td colspan="{len(cols)}"></td></tr>')
    for a in ACTIONS:
        rows.append(f'<tr><td class="stub"><b>{a.code}</b></td>'
                    f'{"".join("<td>✕</td>" if a.code in col.rule.actions else "<td></td>" for col in cols)}</tr>')
    rows.append(f'<tr class="sec"><td class="stub">تندمج في القاعدة</td>{"".join(f"<td>{col.rule.number}</td>" for col in cols)}</tr>')
    return f'<table class="dt full"><caption>جدول (4): جدول القرار الكامل (2⁴ = 16 حالة)</caption>{"".join(rows)}</table>'


def tree_svg() -> str:
    dot = to_dot(font="Plex Arabic")
    svg = subprocess.run(["node", str(HERE / "render_tree.cjs")], input=dot, capture_output=True, text=True,
                         check=True, cwd=HERE).stdout
    return svg[svg.index("<svg"):]


def sample_rows(f: dict) -> str:
    rows = []
    for code in ("QFD-006", "QFD-022", "QFD-003", "QFD-017", "QFD-012", "QFD-026", "QFD-023", "QFD-007"):
        d = f["decisions"][code]
        acts = " + ".join(a.label for a in d.actions)
        val = explain.money(d.measures.order_value) if d.orders else "—"
        rows.append(f'<tr><td class="c"><span class="ltr">{code}</span></td><td>{e(d.product.name)}</td>'
                    f'<td class="c">{explain.fmt(d.measures.forecast)}</td><td class="c">{explain.fmt(d.product.reorder_min)}</td>'
                    f'<td class="c">{explain.fmt(d.measures.days_of_cover)}</td><td class="c">{d.rule.number}</td>'
                    f'<td>{e(acts)}</td><td class="c">{val}</td></tr>')
    return "".join(rows)


def fig(src: str, caption: str, width: str = "100%") -> str:
    return f'<figure><img src="assets/{src}" style="width:{width}"><figcaption>{caption}</figcaption></figure>'


# --- sections ------------------------------------------------------------------

def cover() -> str:
    rubric = [
        ("الأول", "تعريف وتلخيص المشكلة الرئيسية في الحالة", "تحديد المشكلة / تلخيص المشكلة", "2"),
        ("الثاني", "جمع المعلومات والأدلة المناسبة لبناء قرارات العمل", "جمع الأدلة / تحديد المتغيرات", "2"),
        ("الثالث", "تحديد بدائل الحل للمشكلة", "تطوير بدائل متعددة / إيجابيات وسلبيات البدائل", "4"),
        ("الرابع", "استخلاص النتائج وبناء القرار", "اختيار البديل المناسب / كيفية التنفيذ", "7"),
    ]
    rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td></td></tr>" for a, b, c, d in rubric)
    return f"""
<section class="cover">
  <img class="top" src="assets/qu-header.png">
  <div class="course">مقرر تحليل وتصميم الأعمال 1</div>
  <div class="band">
    <div class="kind">دراسة حالة</div>
    <div class="title">منصة «مدرار» لقرار إعادة طلب المخزون</div>
    <div class="sub">نموذج منطقي (شجرة قرار وجدول قرار) مع شرح للقرار (XAI) لموزع مواد غذائية في منطقة القصيم</div>
  </div>
  <table class="info">
    <tr><td>اسم الطالب: {STUDENT}</td><td>الرقم الجامعي: {STUDENT_ID}</td></tr>
    <tr><td>اسم المشرف: د. علاء الدين الميهوب</td><td>اسم المقرر: نما 364 تحليل وتصميم الأعمال 1</td></tr>
    <tr><td colspan="2" style="text-align:center">الفصل الدراسي الأول للعام الدراسي 1448هـ</td></tr>
  </table>
  <table class="rubric">
    <tr><th>المحاور</th><th>عنصر التقييم</th><th>أداة التقييم</th><th>الدرجة القصوى</th><th>الدرجة المكتسبة</th></tr>
    {rows}
    <tr><th colspan="3">المجموع</th><th>15</th><th></th></tr>
  </table>
  <div class="bottom"><img src="assets/qu-footer.png"></div>
</section>"""


def contents() -> str:
    items = ["1. تعريف المشكلة", "2. الأدلة وتحديد الشروط (المتغيرات)", "3. تحديد النتائج (القرارات الممكنة)",
             "4. بدائل الحل واختيار البديل المناسب", "5. بناء النموذج المنطقي", "6. النموذج الرقمي وشرح القرار (XAI)",
             "7. التفكير الناقد", "8. المراجع", "9. المرفقات والروابط الرقمية"]
    lis = "".join(f"<li>{i}</li>" for i in items)
    return f"""
<section class="chapter">
  <h1>المحتويات</h1>
  <ul class="toc">{lis}</ul>
  <h2>ملخص</h2>
  <p>تتناول هذه الدراسة مشكلة قرار إعادة طلب المخزون في شركة توزيع مواد غذائية في منطقة القصيم (بيانات افتراضية)
  تتابع 30 منتجًا من خمسة موردين. حُوِّلت سياسة الشركة إلى أربعة شروط وستة إجراءات، ثم بُني جدول قرار كامل من 16 حالة
  اختُصر إلى 8 قواعد، وشجرة قرار مكافئة له. نُفِّذ النموذج في منصة رقمية عربية قائمة على القواعد فقط، يُدخل فيها المستخدم بيانات المنتج فيحصل على القرار فورًا، ويستطيع طلب شرح القرار: الشروط وأرقامها،
  والقاعدة التي انطبقت، ومسارها في الشجرة، وما الذي يغيّر القرار.</p>
  <div class="note">رابط المنصة: <a href="{PLATFORM_URL}">{PLATFORM_URL}</a></div>
</section>"""


def problem(f: dict) -> str:
    return f"""
<section class="chapter">
  <h1>1. تعريف المشكلة</h1>
  <h2>1.1 نبذة عن النظام محل الدراسة</h2>
  <p>«شركة القصيم للمواد الغذائية» (شركة افتراضية) توزع 30 منتجًا في ست فئات: التمور، والألبان، والأرز والحبوب،
  والمشروبات، والقهوة والبهارات، والزيوت والمعلبات، وتشتري من خمسة موردين يختلفون في السعر ومدة التوريد.
  لكل منتج حد أدنى للمخزون (نقطة إعادة الطلب) وحد أعلى. اليوم يراجع موظف المشتريات المخزون يدويًا في نظام ERP،
  ويقرر بخبرته الشخصية: هل يطلب الآن؟ وكم يطلب؟ وهل المنتج راكد ويحتاج تصريفًا؟</p>
  <p>تقترح هذه الدراسة نظام «مدرار» لدعم هذا القرار بطريقة <b>النمذجة المنطقية</b> (الفصل السابع):
  تحويل سياسة الشركة إلى شروط وقواعد واضحة يمكن فحصها وتطبيقها وشرحها، بدل الاعتماد على تقدير الموظف وحده.</p>
  <h2>1.2 المشكلة</h2>
  <p>القرار اليدوي يتأثر بخبرة الموظف ووقته، فقد يتأخر طلب منتج سريع البيع حتى ينفد، أو يُطلب منتج يكفي مخزونه أسابيع،
  أو يبقى منتج راكد في المستودع حتى تنتهي صلاحيته، أو يصدر أمر شراء كبير دون مراجعة المدير. ولا يوجد سجل يوضح
  <b>لماذا</b> اتُّخذ القرار، فيصعب مراجعته أو تعليمه لموظف جديد.</p>
  <h2>1.3 القرار المطلوب اتخاذه</h2>
  <div class="note">لكل منتج: <b>هل نعيد طلبه الآن (بشكل عاجل أو عادي)، أم لا نطلب، أم نصفّيه؟</b>
  وإذا طلبناه: <b>هل يحتاج أمر الشراء موافقة المدير؟</b></div>
</section>"""


def evidence(f: dict) -> str:
    d = f["decisions"]
    return f"""
<section class="chapter">
  <h1>2. الأدلة وتحديد الشروط</h1>
  <h2>2.1 الأدلة على وجود المشكلة</h2>
  <ul>
    <li>في بيانات الشركة، <b>6 منتجات من 30</b> عند الحد الأدنى أو قريبة منه (في حدود 10% فوقه)، ومنها
    «لبن طازج 1 لتر» الذي يكفي مخزونه <b>{explain.fmt(d["QFD-006"].measures.days_of_cover)} يوم</b> فقط بمعدل
    بيع {explain.fmt(d["QFD-006"].product.daily_demand)} وحدة يوميًا، والطلب عليه في ازدياد (+30%).</li>
    <li>في المقابل، «زعفران 1 جم» يكفي مخزونه <b>{explain.fmt(d["QFD-023"].measures.days_of_cover)} يومًا</b> والطلب عليه يتناقص،
    أي أن رأس المال مجمد في منتج بطيء الحركة.</li>
    <li>«أرز بسمتي سيلا» و«زيت دوار الشمس» تحت الحد الأدنى تقريبًا، لكن الطلب عليهما يتناقص (−50% و−40%)
    ومخزونهما يكفي {explain.fmt(d["QFD-012"].measures.days_of_cover)} و{explain.fmt(d["QFD-026"].measures.days_of_cover)} يومًا.
    هنا يختلف قرار موظف عن آخر، وهذا دليل على أن القرار غير موحد.</li>
    <li>تقدير زمن القرار اليدوي لهذه المنتجات الستة في نظام Odoo بطريقة KLM (نموذج مستوى ضغطات المفاتيح)
    هو نحو <b>5.6 دقيقة</b> لمستخدم متمرس، دون احتساب وقت التفكير والتردد.</li>
  </ul>
  <h2>2.2 المتغيرات (المدخلات)</h2>
  <table><caption>جدول (1): المتغيرات التي يدخلها المستخدم لكل منتج</caption>
    <tr><th>المتغير</th><th>المعنى</th><th>الوحدة</th></tr>
    <tr><td>الكمية في المستودع</td><td>الرصيد الحالي</td><td>وحدة</td></tr>
    <tr><td>الكمية القادمة</td><td>كميات في أوامر شراء مؤكدة لم تصل بعد</td><td>وحدة</td></tr>
    <tr><td>الحد الأدنى / الحد الأعلى</td><td>نقطة إعادة الطلب، والمستوى الذي نطلب حتى نصل إليه</td><td>وحدة</td></tr>
    <tr><td>متوسط المبيعات اليومية</td><td>متوسط آخر 28 يومًا</td><td>وحدة/يوم</td></tr>
    <tr><td>تغير الطلب</td><td>اتجاه الطلب خلال آخر 28 يومًا</td><td>%</td></tr>
    <tr><td>مدة التوريد</td><td>الأيام من الطلب حتى وصول البضاعة من المورد</td><td>يوم</td></tr>
    <tr><td>سعر الوحدة</td><td>سعر المورد قبل ضريبة القيمة المضافة (15%)</td><td>ريال</td></tr>
  </table>
  <p>ومن هذه المتغيرات يحسب النظام: <b>المخزون المتوقع</b> = الموجود + القادم، و<b>أيام التغطية</b> = المخزون المتوقع ÷ المبيعات اليومية،
  و<b>الكمية المقترحة</b> = الحد الأعلى − المخزون المتوقع، و<b>قيمة الطلب</b> = الكمية × السعر × 1.15.</p>
  <h2>2.3 الشروط التي تؤثر في القرار</h2>
  <table><caption>جدول (2): الشروط وقيم سياسة الشركة الافتراضية (قابلة للتعديل في المنصة)</caption>
    <tr><th>الرمز</th><th>الشرط</th><th>طريقة الحساب</th></tr>
    <tr><td>C1</td><td>المخزون منخفض</td><td>المخزون المتوقع ≤ الحد الأدنى × 1.10</td></tr>
    <tr><td>C2</td><td>سينفد قبل وصول الطلب</td><td>أيام التغطية ≤ مدة التوريد + 3 أيام أمان</td></tr>
    <tr><td>C3</td><td>المنتج راكد</td><td>أيام التغطية &gt; 45 يومًا <b>و</b> تغير الطلب ≤ −10%</td></tr>
    <tr><td>C4</td><td>الطلب كبير</td><td>قيمة أمر الشراء شاملة الضريبة &gt; 5,000 ريال</td></tr>
  </table>
  <p>كل شرط له قيمتان فقط (نعم / لا)، فعدد الحالات الممكنة 2⁴ = 16 حالة.</p>
</section>"""


def outcomes() -> str:
    return """
<section class="keep-all">
  <h1 style="margin-top:1.2rem">3. تحديد النتائج (القرارات الممكنة)</h1>
  <table><caption>جدول (3): الإجراءات الممكنة</caption>
    <tr><th>الرمز</th><th>الإجراء</th><th>متى يُستخدم</th></tr>
    <tr><td>A1</td><td>إعادة طلب عاجلة</td><td>المخزون منخفض وسينفد قبل وصول الطلب</td></tr>
    <tr><td>A2</td><td>إعادة طلب عادية</td><td>يجب الطلب لكن المخزون يكفي حتى يصل</td></tr>
    <tr><td>A3</td><td>مراجعة الحد الأدنى للمنتج</td><td>المخزون فوق الحد الأدنى ومع ذلك سينفد قبل وصول الطلب، فالحد الأدنى أقل من اللازم</td></tr>
    <tr><td>A4</td><td>رفع أمر الشراء لموافقة المدير</td><td>قيمة الطلب تتجاوز حد الموافقة (يُضاف إلى A1 أو A2)</td></tr>
    <tr><td>A5</td><td>لا حاجة للطلب الآن</td><td>المخزون كافٍ والطلب طبيعي</td></tr>
    <tr><td>A6</td><td>تصفية المنتج (عرض ترويجي أو خصم)</td><td>المخزون يكفي مدة طويلة والطلب يتناقص</td></tr>
  </table>
  <p>هذه الإجراءات تغطي الخيارات الثلاثة في مثال المقرر لنظام المخزون (إعادة طلب / لا / تصفية)، وتضيف درجة الاستعجال
  والموافقة البشرية لأن الخطأ في أمر شراء كبير مكلف.</p>
</section>"""


def alternatives() -> str:
    rows = [
        ("1. الاستمرار في القرار اليدوي", "لا تكلفة إضافية؛ يستفيد من خبرة الموظف", "بطيء؛ غير موحد؛ لا يوجد تفسير مكتوب؛ يعتمد على شخص واحد"),
        ("2. قواعد إعادة الطلب التلقائية في نظام ERP (حد أدنى / أعلى)", "سريع وتلقائي؛ موجود في Odoo", "لا ينظر لاتجاه الطلب ولا لمدة التوريد؛ لا يقترح التصفية؛ قد يصدر أوامر كبيرة دون موافقة"),
        ("3. شراء برنامج متخصص للتنبؤ بالطلب وتخطيط المخزون", "يراعي المواسم؛ دقيق مع البيانات الكثيرة", "مكلف (ترخيص وتطبيق)؛ يحتاج بيانات تاريخية طويلة وخبرة؛ منطقه مغلق وصعب الشرح للمستخدم والمدير"),
        ("4. نموذج قرار منطقي (شجرة + جدول) مع منصة شارحة", "سريع؛ نفس المدخلات تعطي نفس القرار؛ كل قرار يُشرح بقاعدة؛ سهل التعديل والتدقيق؛ بلا تكلفة تشغيل", "يعتمد على جودة القيم والحدود؛ لا يتعلم وحده؛ لا يغطي ما لم يُكتب في القواعد"),
    ]
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f"""
<section class="chapter">
  <h1>4. بدائل الحل واختيار البديل المناسب</h1>
  <table><caption>جدول: بدائل الحل وإيجابياتها وسلبياتها</caption>
    <tr><th style="width:28%">البديل</th><th>الإيجابيات</th><th>السلبيات</th></tr>{body}</table>
  <h2>4.1 البديل المختار</h2>
  <p>اخترنا <b>البديل الرابع</b>: نموذج قرار منطقي تنفذه منصة رقمية تشرح قراراتها. فهو يعالج أسباب المشكلة مباشرة:
  يوحّد القرار، ويأخذ في الحساب اتجاه الطلب ومدة التوريد (وهو ما ينقص البديل الثاني)، ويشرح كل قرار بقاعدة واضحة
  ويعمل دون تكلفة ترخيص (وهو ما ينقص البديل الثالث). ويمكن لاحقًا تطوير القواعد نفسها دون تغيير طريقة العمل.</p>
  <h2>4.2 كيفية التنفيذ</h2>
  <ol>
    <li>اعتماد الشروط والحدود مع مدير المشتريات (هامش 10%، 3 أيام أمان، 45 يوم ركود، حد موافقة 5,000 ريال).</li>
    <li>بناء جدول القرار وشجرة القرار والتحقق من أنهما كاملان وغير متعارضين (القسم 5).</li>
    <li>بناء المنصة ونشرها، وتجربتها على بيانات المنتجات الثلاثين (القسم 6).</li>
    <li>تشغيل تجريبي لمدة شهر بالتوازي مع القرار اليدوي، ومقارنة النتائج (نفاد المخزون، المخزون الراكد، عدد الطلبات المرفوعة للمدير).</li>
    <li>ربط المنصة بنظام Odoo لقراءة الأرصدة تلقائيًا، ثم مراجعة الحدود كل ربع سنة.</li>
  </ol>
</section>"""


def logical_model(f: dict) -> str:
    return f"""
<section class="chapter">
  <h1>5. بناء النموذج المنطقي</h1>
  <h2>5.1 وصف العملية بالإنجليزية المهيكلة (Structured English)</h2>
<pre>FOR EACH product DO
    forecast      = on_hand + incoming
    days_of_cover = forecast / daily_demand
    order_qty     = reorder_max - forecast
    order_value   = order_qty * unit_price * 1.15
    IF forecast &lt;= reorder_min * 1.10                              -- C1
        IF days_of_cover &lt;= lead_time + 3                          -- C2
            urgent reorder (A1)
        ELSE
            normal reorder (A2)
        IF order_value &gt; 5000 THEN send to manager (A4)            -- C4
    ELSE IF days_of_cover &lt;= lead_time + 3                         -- C2
        normal reorder (A2) AND review reorder_min (A3)
        IF order_value &gt; 5000 THEN send to manager (A4)            -- C4
    ELSE IF days_of_cover &gt; 45 AND trend &lt;= -10%                   -- C3
        clear the product (A6)
    ELSE
        no order now (A5)
END FOR</pre>
  <h2>5.2 جدول القرار الكامل</h2>
  <p>بدأنا بالجدول الكامل: كل التركيبات الممكنة للشروط الأربعة (16 عمودًا)، ولكل عمود الإجراءات المناسبة.</p>
  {full_table_html()}
  <h2>5.3 اختصار جدول القرار</h2>
  <p>طبقنا خطوات الاختصار في المقرر: قارنّا الأعمدة التي تعطي الإجراءات نفسها، ووضعنا «—» مكان الشرط الذي لا يغيّر القرار:</p>
  <ul>
    <li>عندما يكون المخزون منخفضًا أو سينفد (C1 أو C2 = نعم) فالقرار هو الطلب، فلا يهم هل المنتج راكد: C3 = «—».</li>
    <li>عندما لا نطلب (C1 = لا و C2 = لا) فلا توجد قيمة طلب تُعرض على المدير: C4 = «—».</li>
  </ul>
  <p>كل قاعدة مختصرة دمجت عمودين بالضبط، فصار الجدول <b>8 قواعد بدل 16</b>، وكل حالة من الـ 16 تقع تحت قاعدة واحدة فقط
  (الجدول كامل وغير متعارض، وهذا مُتحقق منه آليًا في اختبارات المنصة).</p>
  {simplified_table_html()}
  <table><caption>جدول (6): سبب كل قاعدة</caption>
    <tr><th class="c">القاعدة</th><th>السبب</th></tr>
    {"".join(f'<tr><td class="c">{r.number}</td><td>{e(r.reason)}</td></tr>' for r in RULES)}
  </table>
  <h2>5.4 شجرة القرار</h2>
  <p>الجذر هو الشرط الأهم C1 (هل المخزون منخفض؟)، ثم C2. في فروع الطلب نسأل C4 لتحديد الحاجة لموافقة المدير،
  وفي فرع عدم الطلب نسأل C3 للتمييز بين «لا حاجة للطلب» و«التصفية». كل ورقة في الشجرة هي قاعدة من الجدول المختصر،
  فالشجرة والجدول نموذجان متكافئان للمنطق نفسه.</p>
  <figure class="keep">{TREE[0]}<figcaption>شكل (1): شجرة القرار (تُقرأ من اليمين إلى اليسار)</figcaption></figure>
  <h2>5.5 تطبيق النموذج على بيانات الشركة</h2>
  <table><caption>جدول (7): أمثلة من قرارات النموذج على منتجات الشركة</caption>
    <tr><th>الرمز</th><th>المنتج</th><th>المخزون المتوقع</th><th>الحد الأدنى</th><th>أيام التغطية</th><th>القاعدة</th><th>القرار</th><th>القيمة (ريال)</th></tr>
    {sample_rows(f)}
  </table>
  <p>على المنتجات الثلاثين: <b>{f["ordered"]}</b> منتجات تحتاج طلبًا (منها {f["approval"]} تحتاج موافقة المدير)،
  و<b>{f["clear"]}</b> منتج مقترح للتصفية، و<b>{f["none"]}</b> منتجًا لا تحتاج إجراء. إجمالي قيمة الطلبات المقترحة
  {explain.money(f["value"])} ريال شاملة الضريبة.</p>
</section>"""


def digital() -> str:
    return f"""
<section class="chapter">
  <h1>6. النموذج الرقمي وشرح القرار (XAI)</h1>
  <h2>6.1 المنصة</h2>
  <p>بُنيت منصة ويب عربية (من اليمين لليسار) باسم «مدرار» وبهويته البصرية، ونُشرت على Streamlit Community Cloud:</p>
  <p style="text-align:center"><a class="link-btn" href="{PLATFORM_URL}">فتح المنصة</a><br>
  <a href="{PLATFORM_URL}">{PLATFORM_URL}</a></p>
  <p>تتكون المنصة من خمس صفحات: <b>اتخاذ القرار</b>، و<b>شجرة القرار</b>، و<b>جدول القرار</b> (المختصر والكامل)،
  و<b>كل المنتجات</b>، و<b>عن النظام</b>. وفي الشريط الجانبي «سياسة الشركة»: هامش الأمان وأيام الأمان وحد الركود
  وحد تناقص الطلب وحد الموافقة، ويتغير القرار مباشرة عند تغييرها.</p>
  <h2>6.2 كيف تحقق المنصة المتطلبات</h2>
  <table>
    <tr><th>المتطلب</th><th>ما تقدمه المنصة</th></tr>
    <tr><td>إدخال البيانات</td><td>اختيار منتج من الثلاثين (تُملأ قيمه تلقائيًا ويمكن تعديلها) أو إدخال منتج جديد يدويًا، مع التحقق من صحة القيم (لا قيم سالبة، الحد الأعلى أكبر من الأدنى).</td></tr>
    <tr><td>القرار الفوري</td><td>بطاقة تظهر مع كل تعديل: الإجراء الرئيسي، والإجراءات الإضافية، ورقم القاعدة، والكمية والقيمة وأيام التغطية.</td></tr>
    <tr><td>التجربة التفاعلية</td><td>تعديل أي قيمة أو أي حد من سياسة الشركة يغيّر القرار فورًا؛ وصفحة «كل المنتجات» تطبق النموذج على الثلاثين معًا.</td></tr>
    <tr><td>شرح القرار عند الطلب (XAI)</td><td>زر «لماذا هذا القرار؟» يعرض أربعة أجزاء (الشكلان 3 و4).</td></tr>
  </table>
  {fig("app-rule2.png", "شكل (2): إدخال بيانات «هيل أخضر 250 جم» والقرار الفوري: إعادة طلب عاجلة مع رفع الطلب للمدير (القاعدة 2)", "85%")}
  <h2>6.3 شرح القرار (XAI)</h2>
  <p>الشرح يُبنى من الشروط والقواعد نفسها التي اتُّخذ بها القرار، فهو مطابق دائمًا لما قرره النظام:</p>
  <ol>
    <li><b>الشروط وقيمها:</b> لكل شرط سؤاله، والأرقام التي حُسب منها (مثل: أيام التغطية = 85 ÷ 55 = 1.5 يوم، والحد = 1 + 3 = 4)،
    وإجابته، وهل أثّر في القرار أم كان «—» في هذه القاعدة.</li>
    <li><b>القاعدة التي انطبقت:</b> بصيغة IF … THEN، مع تظليل عمودها في جدول القرار.</li>
    <li><b>مسار القرار في الشجرة:</b> الفروع التي مر بها القرار مرسومة بخط عريض.</li>
    <li><b>ما الذي يغيّر القرار؟</b> لكل شرط مؤثر: لو تغيرت إجابته، ما القاعدة التي ستنطبق (تفسير مضاد للواقع، Counterfactual).</li>
  </ol>
  {fig("app-why-1.png", "شكل (3): شرح قرار «لبن طازج 1 لتر»: الشروط وأرقامها، والقاعدة 1 مظللة في جدول القرار", "85%")}
  {fig("app-why-2.png", "شكل (4): مسار القرار في الشجرة، وما الذي يغيّر القرار", "80%")}
  {fig("app-batch.png", "شكل (5): صفحة «كل المنتجات»: ملخص القرارات على بيانات الشركة (جزء من الجدول)", "75%")}
  <h2>6.4 أدوات البناء</h2>
  <ul>
    <li><b>Claude Code:</b> أداة برمجة (من أدوات الذكاء الاصطناعي التوليدي المقترحة في متطلبات دراسة الحالة) استُخدمت في كتابة كود المنصة
    واختباراته فقط. المنصة نفسها لا تحتوي أي ذكاء اصطناعي: القرار والشرح من القواعد.</li>
    <li><b>Python و Streamlit:</b> لغة المنصة وإطار الواجهة. <b>GitHub:</b> حفظ الكود. <b>Streamlit Community Cloud:</b> النشر المجاني.</li>
    <li><b>pytest:</b> 41 اختبارًا آليًا تتحقق من كل قاعدة، ومن حدود الشروط، ومن تطابق الشجرة مع الجدول في الحالات الـ 16.</li>
  </ul>
</section>"""


def critical(f: dict) -> str:
    d = f["decisions"]
    return f"""
<section class="chapter">
  <h1>7. التفكير الناقد</h1>
  <h2>7.1 مدى دقة النظام</h2>
  <p>النظام <b>دقيق في تنفيذ القواعد</b>: نفس المدخلات تعطي نفس القرار دائمًا، وتتحقق 41 اختبارًا آليًا من كل قاعدة ومن الحدود
  (مثل أن المخزون عند 110 بالضبط مع حد أدنى 100 يعتبر منخفضًا، و111 لا يعتبر)، ومن أن كل حالة من الـ 16 تقع تحت قاعدة واحدة،
  وأن الشجرة تصل لنفس قاعدة الجدول. وعلى بيانات الشركة اكتشف النظام المنتجات الستة المنخفضة كلها.</p>
  <p>لكن دقة <b>القرار نفسه</b> تعتمد على صحة القواعد والحدود. مثال: «زيت دوار الشمس» قريب من الحد الأدنى فيطلبه النظام
  ({explain.fmt(d["QFD-026"].measures.order_qty)} وحدة)، مع أن مخزونه يكفي {explain.fmt(d["QFD-026"].measures.days_of_cover)} يومًا
  والطلب عليه يتناقص 40%. الموظف الخبير قد يؤجل طلبه، وهو قرار قد يكون
  أكثر حكمة. أي أن القاعدة C1 وحدها قد تؤدي إلى <b>طلب زائد</b> عندما يكون الحد الأدنى غير محدث.</p>
  <h2>7.2 نقاط القوة</h2>
  <ul>
    <li>شفافية كاملة: كل قرار يُشرح بالأرقام والقاعدة، ويمكن للمدير تدقيقه.</li>
    <li>سرعة: القرار فوري بدل دقائق من المراجعة اليدوية لكل مجموعة منتجات.</li>
    <li>توحيد القرار: لا يختلف باختلاف الموظف أو مزاجه أو ضغط العمل.</li>
    <li>رقابة بشرية: الطلبات الكبيرة لا تُنفذ إلا بموافقة المدير.</li>
    <li>سهولة التعديل: تغيير سياسة الشركة يكون بتغيير قيمة، ويظهر أثره فورًا.</li>
    <li>بلا تكلفة تشغيل ولا يحتاج أنظمة أو خدمات خارجية.</li>
  </ul>
  <h2>7.3 نقاط الضعف</h2>
  <ul>
    <li>المتوسط اليومي لآخر 28 يومًا لا يرى المواسم (رمضان، الصيف، موسم التمور)، فقد يتأخر الطلب قبل الموسم.</li>
    <li>الكمية تُحسب للوصول إلى الحد الأعلى فقط، دون مراعاة الكمية الاقتصادية للطلب أو خصومات الكميات أو الحد الأدنى للمورد.</li>
    <li>النظام لا يختار المورد ولا يقارن العروض؛ يستخدم سعر ومدة المورد الرئيسي فقط.</li>
    <li>القيم مدخلة يدويًا في المنصة، فخطأ الإدخال يعطي قرارًا خاطئًا (وإن كان الشرح يكشفه بسرعة).</li>
    <li>الشروط ثنائية (نعم/لا) بحدود حادة: 5,000 ريال تمر دون موافقة و5,000.01 تحتاج موافقة.</li>
  </ul>
  <h2>7.4 احتمالية وجود أخطاء أو تحيز في القرار</h2>
  <ul>
    <li><b>تحيز الحدود المختارة:</b> القيم (10%، 3 أيام، 45 يومًا، 5,000 ريال) اختيرت بالتقدير، وهي تفضّل تجنب نفاد المخزون على تقليل التخزين.
    منتج غالٍ مثل العجوة يُرفع للمدير دائمًا، ومنتج رخيص لا يُرفع حتى لو كانت كميته ضخمة.</li>
    <li><b>تحيز ضد المنتجات الجديدة:</b> منتج بلا مبيعات سابقة يُعتبر مخزونه بلا نهاية، فقد يُقترح للتصفية قبل أن يأخذ فرصته.</li>
    <li><b>بيانات غير ممثلة:</b> انقطاع المخزون في الماضي يخفض المبيعات المسجلة، فيقل الطلب المحسوب ويتكرر الانقطاع.</li>
    <li><b>خطأ الأنظمة القائمة على القواعد:</b> أي حالة لم تُكتب لها قاعدة (منتج قريب الانتهاء، مورد متوقف) لن يراها النظام.</li>
  </ul>
  <h2>7.5 كيف يمكن تحسين النظام</h2>
  <ul>
    <li>ربط المنصة بنظام Odoo لقراءة الأرصدة والمبيعات تلقائيًا بدل الإدخال اليدوي.</li>
    <li>إضافة شرط للموسمية وتاريخ الصلاحية، وشرط لمعرفة هل المنتج جديد.</li>
    <li>حساب الكمية بالكمية الاقتصادية للطلب (EOQ) ومخزون الأمان المبني على تذبذب الطلب.</li>
    <li>إضافة جدول قرار ثانٍ لاختيار المورد (السعر، مدة التوريد، الموثوقية).</li>
    <li>منطقة رمادية لحد الموافقة (مثلًا 4,500–5,500 ريال) يُكتفى فيها بإشعار المدير.</li>
    <li>حفظ سجل لكل قرار (المدخلات والقاعدة والنتيجة) وتقرير شهري يقارن قرارات النظام بقرارات المدير.</li>
    <li>مراجعة الحدود دوريًا بمقارنة قرارات النظام بالنتائج الفعلية (نفاد، ركود، هدر).</li>
  </ul>
</section>"""


def references() -> str:
    refs = [
        "Dennis, A., Wixom, B. H., &amp; Roth, R. M. (2019). <i>Systems analysis and design</i> (7th ed.). Wiley.",
        "Valacich, J. S., &amp; George, J. F. (2020). <i>Modern systems analysis and design</i> (9th ed.). Pearson.",
        "Silver, E. A., Pyke, D. F., &amp; Thomas, D. J. (2017). <i>Inventory and production management in supply chains</i> (4th ed.). CRC Press.",
        "Barredo Arrieta, A., Díaz-Rodríguez, N., Del Ser, J., Bennetot, A., Tabik, S., Barbado, A., ... Herrera, F. (2020). "
        "Explainable Artificial Intelligence (XAI): Concepts, taxonomies, opportunities and challenges toward responsible AI. "
        "<i>Information Fusion, 58</i>, 82–115. https://doi.org/10.1016/j.inffus.2019.12.012",
        "Streamlit. (2026). <i>Streamlit documentation</i>. https://docs.streamlit.io",
        "Odoo S.A. (2024). <i>Odoo 17.0 documentation: Inventory</i>. https://www.odoo.com/documentation/17.0/",
        "Anthropic. (2026). <i>Claude Code</i> [Software development tool]. https://www.anthropic.com/claude-code",
    ]
    ar = ("جامعة القصيم، كلية الأعمال والاقتصاد. (1448هـ). <i>تحليل وتصميم الأعمال 1 (نما 364): الفصل السابع، "
          "النمذجة المنطقية</i> [شرائح المقرر].")
    lis = "".join(f'<li style="direction:ltr;text-align:left">{r}</li>' for r in refs)
    return f"""
<section class="chapter">
  <h1>8. المراجع</h1>
  <p>وُثقت المراجع بأسلوب APA (الإصدار السابع).</p>
  <ul><li>{ar}</li></ul>
  <ul style="direction:ltr;padding-left:1.3rem;padding-right:0">{lis}</ul>
</section>"""


def links() -> str:
    return f"""
<section>
  <h1 style="margin-top:1.4rem">9. المرفقات والروابط الرقمية</h1>
  <table>
    <tr><th style="width:30%">المرفق</th><th>الرابط</th></tr>
    <tr><td>رابط المنصة الإلكترونية</td><td><a class="link-btn" href="{PLATFORM_URL}">فتح منصة مدرار</a><br>
      <a href="{PLATFORM_URL}">{PLATFORM_URL}</a></td></tr>
    <tr><td>الكود المصدري للمنصة (GitHub)</td><td><a href="{REPO_URL}">{REPO_URL}</a></td></tr>
  </table>
</section>"""


def page(body: str) -> str:
    css = (HERE / "fonts.css").read_text(encoding="utf-8") + (HERE / "report.css").read_text(encoding="utf-8")
    return (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            f"<title>دراسة حالة MIS364 - مدرار</title><style>{css}</style></head><body>{body}</body></html>")


def report_body() -> str:
    f = facts()
    return "".join([cover(), contents(), problem(f), evidence(f), outcomes(), alternatives(), logical_model(f),
                    digital(), critical(f), references(), links()])


def tree_png(svg: str) -> None:
    src = HERE / "tree.html"
    src.write_text(page(svg), encoding="utf-8")
    subprocess.run(["node", str(HERE / "render_png.cjs"), str(src), str(HERE / "assets" / "tree.png")],
                   check=True, cwd=HERE)


def build() -> tuple[Path, Path]:
    from to_docx import build_docx
    svg = tree_svg()
    TREE[0] = svg
    src = HERE / "report.html"
    src.write_text(page(report_body()), encoding="utf-8")
    subprocess.run(["node", str(HERE / "render_pdf.cjs"), str(src), str(OUT_PDF)], check=True, cwd=HERE)
    tree_png(svg)
    TREE[0] = '<img src="assets/tree.png">'
    word_src = HERE / "report_word.html"
    word_src.write_text(page(report_body()), encoding="utf-8")
    build_docx(word_src, OUT_DOCX, HERE)
    return OUT_PDF, OUT_DOCX


if __name__ == "__main__":
    print(build())
