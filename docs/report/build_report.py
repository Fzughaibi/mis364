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
from decision.model import ACTIONS, CONDITIONS, RULES, decide  # noqa: E402
from decision.samples import sample_applicants  # noqa: E402
from decision.table import full_table  # noqa: E402
from decision.tree import to_dot  # noqa: E402
from ui.render import verdict_tone  # noqa: E402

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


def facts() -> dict[str, object]:
    samples = sample_applicants()
    decisions = {code: decide(a) for code, a in samples.items()}
    tones = {code: verdict_tone(d) for code, d in decisions.items()}
    return {"n": len(samples), "decisions": decisions,
            "approve": list(tones.values()).count("approve"), "reduce": list(tones.values()).count("reduce"),
            "committee": list(tones.values()).count("committee"), "reject": list(tones.values()).count("reject")}


def sample_rows(f: dict) -> str:
    rows = []
    for code, d in f["decisions"].items():
        a = d.applicant
        acts = " + ".join(x.label for x in d.actions)
        offer = explain.money(d.offered_amount) if d.offered_amount else "—"
        rows.append(f'<tr><td class="c"><span class="ltr">{code}</span></td><td>{e(a.name)}</td>'
                    f'<td class="c">{explain.money(a.salary)}</td><td class="c">{explain.money(a.amount)}</td>'
                    f'<td class="c">{explain.fmt(d.measures.dbr)}%</td><td class="c">{a.credit_score}</td>'
                    f'<td class="c">{d.rule.number}</td><td>{e(acts)}</td><td class="c">{offer}</td></tr>')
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
    <div class="title">«ميزان»: نظام دعم قرار الموافقة على التمويل الشخصي</div>
    <div class="sub">نموذج منطقي (شجرة قرار وجدول قرار) مع شرح للقرار (XAI)</div>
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
  <p>تتناول هذه الدراسة قرار الموافقة على طلبات التمويل الشخصي في جهة تمويل (حالة افتراضية). حُوِّلت سياسة الجهة
  وتعليمات البنك المركزي السعودي إلى أربعة شروط (نسبة الاستقطاع، والسجل الائتماني، والاستقرار الوظيفي، ومبلغ التمويل)
  وأربعة إجراءات (الموافقة، وعرض مبلغ أقل، ورفع الطلب للجنة الائتمان، والرفض). بُني جدول قرار كامل من 16 حالة
  اختُصر إلى 7 قواعد، وشجرة قرار مكافئة له، ثم نُفِّذ النموذج في منصة رقمية عربية باسم «ميزان» قائمة على القواعد فقط،
  يُدخل فيها المستخدم بيانات الطلب فيحصل على القرار فورًا، ويستطيع طلب شرح القرار: الشروط وأرقامها، والقاعدة التي
  انطبقت، ومسارها في الشجرة، وما الذي يغيّر القرار.</p>
  <div class="note">رابط المنصة: <a href="{PLATFORM_URL}">{PLATFORM_URL}</a></div>
</section>"""


def problem(f: dict) -> str:
    return """
<section class="chapter">
  <h1>1. تعريف المشكلة</h1>
  <h2>1.1 نبذة عن النظام محل الدراسة</h2>
  <p>جهة تمويل (حالة افتراضية) تقدم التمويل الشخصي للموظفين والمتقاعدين بمبالغ تصل إلى عدة مئات من الآلاف ولمدة
  حتى 60 شهرًا، ويُسدَّد بأقساط شهرية تُستقطع من الراتب. يستقبل موظف الائتمان الطلب، ويراجع الراتب والالتزامات
  الحالية وتقرير السجل الائتماني ومدة الخدمة، ثم يقرر: هل يوافق؟ وبأي مبلغ؟ وهل يرفع الطلب للجنة الائتمان؟</p>
  <p>تقترح هذه الدراسة نظام «ميزان» لدعم هذا القرار بطريقة <b>النمذجة المنطقية</b> (الفصل السابع): تحويل السياسة
  إلى شروط وقواعد واضحة يمكن فحصها وتطبيقها وشرحها، بدل الاعتماد على تقدير الموظف وحده.</p>
  <h2>1.2 المشكلة</h2>
  <p>القرار اليدوي يختلف باختلاف الموظف وخبرته وضغط العمل، فقد يُقبل طلب يتجاوز قسطه الحد النظامي من الراتب
  فيتعثر العميل وتخالف الجهة التعليمات، أو يُرفض عميل مؤهل كان يمكن قبوله بمبلغ أقل، أو يُعتمد مبلغ كبير دون عرضه
  على اللجنة. ولا يُكتب في الغالب <b>لماذا</b> قُبل الطلب أو رُفض، فيصعب على العميل فهم القرار وعلى المدقق مراجعته.</p>
  <h2>1.3 القرار المطلوب اتخاذه</h2>
  <div class="note">لكل طلب تمويل: <b>هل نوافق عليه كما هو، أم نعرض مبلغًا أقل، أم نرفعه للجنة الائتمان، أم نرفضه؟</b></div>
</section>"""


def evidence(f: dict) -> str:
    d = f["decisions"]
    fahd, noura = d["APP-003"], d["APP-004"]
    return f"""
<section class="chapter">
  <h1>2. الأدلة وتحديد الشروط</h1>
  <h2>2.1 الأدلة على وجود المشكلة</h2>
  <ul>
    <li><b>قيد نظامي ملزم:</b> تنص مبادئ التمويل المسؤول للأفراد الصادرة عن البنك المركزي السعودي على ألا يتجاوز
    إجمالي الأقساط المستقطعة من الراتب 33.33% للموظف و25% للمتقاعد، وألا تزيد مدة التمويل على 60 شهرًا. أي قرار
    يدوي يغفل هذا الحساب يعرّض الجهة لمخالفة نظامية.</li>
    <li><b>الحساب ليس بديهيًا:</b> في الأمثلة، طلب «{e(fahd.applicant.name)}» بمبلغ {explain.money(fahd.applicant.amount)} ريال يبدو
    معقولًا لراتب {explain.money(fahd.applicant.salary)} ريال، لكن قسطه مع التزاماته يصل إلى {explain.fmt(fahd.measures.dbr)}% من الراتب.
    القرار الصحيح ليس الرفض ولا القبول، بل عرض {explain.money(fahd.measures.max_amount)} ريال.</li>
    <li><b>تعدد العوامل:</b> القرار يجمع الدخل والالتزامات والسجل الائتماني ومدة الخدمة والمبلغ وصلاحية الموظف، ومع
    تعدد التركيبات (16 حالة) يسهل أن يختلف قرار موظف عن آخر في الحالة نفسها.</li>
    <li><b>غياب التفسير:</b> العميل المرفوض يستحق معرفة السبب، والمدقق يحتاج أن يعرف القاعدة التي طُبقت، وهذا غير
    متاح في القرار اليدوي غير الموثق.</li>
  </ul>
  <h2>2.2 المتغيرات (المدخلات)</h2>
  <table><caption>جدول (1): المتغيرات التي يدخلها المستخدم لكل طلب</caption>
    <tr><th>المتغير</th><th>المعنى</th><th>الوحدة</th></tr>
    <tr><td>الراتب الشهري أو المعاش</td><td>الدخل الذي تُحسب منه نسبة الاستقطاع</td><td>ريال</td></tr>
    <tr><td>الأقساط الشهرية الحالية</td><td>التزامات العميل القائمة</td><td>ريال</td></tr>
    <tr><td>مبلغ التمويل المطلوب</td><td>أصل التمويل</td><td>ريال</td></tr>
    <tr><td>مدة التمويل</td><td>حتى 60 شهرًا</td><td>شهر</td></tr>
    <tr><td>الدرجة الائتمانية</td><td>من تقرير السجل الائتماني (300–900)</td><td>درجة</td></tr>
    <tr><td>تعثر قائم</td><td>هل يوجد دين متأخر غير مسدد في السجل الآن</td><td>نعم/لا</td></tr>
    <tr><td>مدة الخدمة</td><td>لدى جهة العمل الحالية</td><td>شهر</td></tr>
    <tr><td>متقاعد</td><td>يغيّر حد الاستقطاع ولا ينطبق عليه شرط مدة الخدمة</td><td>نعم/لا</td></tr>
  </table>
  <p>ومن هذه المتغيرات يحسب النظام (بنسبة ربح سنوية ثابتة 4%): <b>إجمالي السداد</b> = المبلغ × (1 + 4% × المدة ÷ 12)،
  و<b>القسط</b> = إجمالي السداد ÷ المدة، و<b>نسبة الاستقطاع</b> = (الأقساط الحالية + القسط الجديد) ÷ الراتب،
  و<b>أكبر مبلغ ممكن</b> = (الحد × الراتب − الأقساط الحالية) × المدة ÷ (1 + 4% × المدة ÷ 12).</p>
  <h2>2.3 الشروط التي تؤثر في القرار</h2>
  <table><caption>جدول (2): الشروط وقيم السياسة الافتراضية (قابلة للتعديل في المنصة)</caption>
    <tr><th>الرمز</th><th>الشرط</th><th>طريقة الحساب</th></tr>
    <tr><td>C1</td><td>نسبة الاستقطاع ضمن الحد</td><td>نسبة الاستقطاع ≤ 33.33% للموظف أو ≤ 25% للمتقاعد</td></tr>
    <tr><td>C2</td><td>السجل الائتماني سليم</td><td>الدرجة الائتمانية ≥ 600 <b>و</b> لا يوجد تعثر قائم</td></tr>
    <tr><td>C3</td><td>الاستقرار الوظيفي كافٍ</td><td>مدة الخدمة ≥ 12 شهرًا <b>أو</b> العميل متقاعد</td></tr>
    <tr><td>C4</td><td>المبلغ أكبر من صلاحية الموظف</td><td>المبلغ المطلوب &gt; 150,000 ريال</td></tr>
  </table>
  <p>كل شرط له قيمتان فقط (نعم / لا)، فعدد الحالات الممكنة 2⁴ = 16 حالة.</p>
</section>"""


def outcomes() -> str:
    return """
<section class="keep-all">
  <h1 style="margin-top:1.2rem">3. تحديد النتائج (القرارات الممكنة)</h1>
  <table><caption>جدول (3): الإجراءات الممكنة</caption>
    <tr><th>الرمز</th><th>الإجراء</th><th>متى يُستخدم</th></tr>
    <tr><td>A1</td><td>الموافقة على التمويل</td><td>الطلب يستوفي الشروط بالمبلغ المطلوب</td></tr>
    <tr><td>A2</td><td>عرض مبلغ أقل يناسب نسبة الاستقطاع</td><td>العميل مؤهل لكن القسط يتجاوز الحد، فيُعرض أكبر مبلغ يناسب دخله</td></tr>
    <tr><td>A3</td><td>رفع الطلب للجنة الائتمان</td><td>المبلغ كبير، أو مدة الخدمة قصيرة مع قدرة سداد سليمة</td></tr>
    <tr><td>A4</td><td>رفض الطلب</td><td>السجل الائتماني غير سليم، أو القسط مرتفع مع عدم استقرار وظيفي</td></tr>
  </table>
  <p>هذه الإجراءات تغطي القرارات المعتادة في جهات التمويل: القبول، والقبول المشروط بتعديل المبلغ، والتصعيد لصاحب صلاحية
  أعلى، والرفض. وقد يجتمع إجراءان في قرار واحد (مثل الموافقة مع رفع الطلب للجنة).</p>
</section>"""


def alternatives() -> str:
    rows = [
        ("1. الاستمرار في المراجعة اليدوية", "لا تكلفة إضافية؛ يستفيد من خبرة موظف الائتمان",
         "بطيء؛ غير موحد بين الموظفين؛ احتمال خطأ في حساب نسبة الاستقطاع؛ لا يوجد تفسير مكتوب"),
        ("2. حاسبة نسبة استقطاع في جدول بيانات", "بسيطة وسريعة؛ تمنع تجاوز الحد النظامي",
         "تعالج شرطًا واحدًا فقط؛ لا تنظر للسجل الائتماني ولا الاستقرار الوظيفي ولا الصلاحيات؛ لا تعطي قرارًا"),
        ("3. نموذج تقييم ائتماني إحصائي (Scorecard)", "يقدّر احتمال التعثر بدقة مع بيانات كثيرة",
         "يحتاج بيانات تاريخية كبيرة عن التعثر؛ مكلف في البناء والتحديث؛ أصعب في الشرح للعميل والمدقق"),
        ("4. نموذج قرار منطقي (شجرة + جدول) مع منصة شارحة", "يلتزم بالتعليمات آليًا؛ نفس المدخلات تعطي نفس القرار؛ كل قرار يُشرح بقاعدة؛ سهل التدقيق والتعديل؛ بلا تكلفة تشغيل",
         "يعتمد على جودة الحدود المختارة؛ لا يقدّر احتمال التعثر بدقة؛ لا يغطي ما لم يُكتب في القواعد"),
    ]
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f"""
<section class="chapter">
  <h1>4. بدائل الحل واختيار البديل المناسب</h1>
  <table><caption>جدول: بدائل الحل وإيجابياتها وسلبياتها</caption>
    <tr><th style="width:28%">البديل</th><th>الإيجابيات</th><th>السلبيات</th></tr>{body}</table>
  <h2>4.1 البديل المختار</h2>
  <p>اخترنا <b>البديل الرابع</b>: نموذج قرار منطقي تنفذه منصة رقمية تشرح قراراتها. فهو يعالج أسباب المشكلة مباشرة:
  يطبق حد الاستقطاع النظامي في كل طلب، ويجمع الشروط الأربعة في قرار واحد موحد (وهو ما ينقص البديل الثاني)، ويشرح كل
  قرار بقاعدة واضحة دون الحاجة لبيانات تعثر تاريخية (وهو ما ينقص البديل الثالث). ويمكن لاحقًا إضافة نموذج تقييم
  إحصائي كشرط إضافي داخل الجدول نفسه.</p>
  <h2>4.2 كيفية التنفيذ</h2>
  <ol>
    <li>اعتماد الشروط والحدود مع إدارة الائتمان والالتزام (حدود البنك المركزي، الدرجة 600، 12 شهر خدمة، صلاحية 150,000 ريال).</li>
    <li>بناء جدول القرار وشجرة القرار والتحقق من أنهما كاملان وغير متعارضين (القسم 5).</li>
    <li>بناء المنصة ونشرها، وتجربتها على طلبات افتراضية تغطي كل القواعد (القسم 6).</li>
    <li>تشغيل تجريبي لمدة شهر بالتوازي مع القرار اليدوي، ومقارنة القرارات المختلفة ومراجعة أسبابها.</li>
    <li>ربط المنصة بنظام الطلبات وبتقرير السجل الائتماني آليًا، ومراجعة الحدود كل ربع سنة بناءً على نسب التعثر الفعلية.</li>
  </ol>
</section>"""


def logical_model(f: dict) -> str:
    return f"""
<section class="chapter">
  <h1>5. بناء النموذج المنطقي</h1>
  <h2>5.1 وصف العملية بالإنجليزية المهيكلة (Structured English)</h2>
<pre>FOR EACH application DO
    installment = amount * (1 + profit_rate * term / 12) / term
    dbr         = (obligations + installment) / salary * 100
    cap         = 25% IF retired ELSE 33.33%
    IF credit_score &lt; 600 OR has_default                       -- C2 = N
        reject (A4)
    ELSE IF dbr &lt;= cap                                          -- C1 = Y
        IF service_months &gt;= 12 OR retired                      -- C3 = Y
            approve (A1)
            IF amount &gt; 150000 THEN send to credit committee (A3) -- C4
        ELSE
            send to credit committee (A3)
    ELSE                                                        -- C1 = N
        IF service_months &gt;= 12 OR retired                      -- C3 = Y
            offer the largest amount that fits the cap (A2)
            IF amount &gt; 150000 THEN send to credit committee (A3) -- C4
        ELSE
            reject (A4)
END FOR</pre>
  <h2>5.2 جدول القرار الكامل</h2>
  <p>بدأنا بالجدول الكامل: كل التركيبات الممكنة للشروط الأربعة (16 عمودًا)، ولكل عمود الإجراءات المناسبة.</p>
  {full_table_html()}
  <h2>5.3 اختصار جدول القرار</h2>
  <p>طبقنا خطوات الاختصار في المقرر: قارنّا الأعمدة التي تعطي الإجراءات نفسها، ووضعنا «—» مكان الشرط الذي لا يغيّر القرار:</p>
  <ul>
    <li>عندما يكون السجل الائتماني غير سليم (C2 = لا) يُرفض الطلب أيًّا كانت الشروط الأخرى، فاندمجت 8 أعمدة في القاعدة 7.</li>
    <li>عندما تكون مدة الخدمة قصيرة (C3 = لا) لا يغيّر المبلغ (C4) القرار: إما لجنة (القاعدة 5) أو رفض (القاعدة 6).</li>
  </ul>
  <p>فصار الجدول <b>7 قواعد بدل 16</b>، وكل حالة من الـ 16 تقع تحت قاعدة واحدة فقط (الجدول كامل وغير متعارض،
  وهذا مُتحقق منه آليًا في اختبارات المنصة).</p>
  {simplified_table_html()}
  <table><caption>جدول (6): سبب كل قاعدة</caption>
    <tr><th class="c">القاعدة</th><th>السبب</th></tr>
    {"".join(f'<tr><td class="c">{r.number}</td><td>{e(r.reason)}</td></tr>' for r in RULES)}
  </table>
  <h2>5.4 شجرة القرار</h2>
  <p>الجذر هو السجل الائتماني C2 لأنه شرط إقصائي يحسم القرار وحده، ثم نسبة الاستقطاع C1، ثم الاستقرار الوظيفي C3،
  ثم مبلغ التمويل C4 في الفروع التي يُقبل فيها الطلب أو يُعرض فيها مبلغ أقل. كل ورقة في الشجرة هي قاعدة من الجدول
  المختصر، فالشجرة والجدول نموذجان متكافئان للمنطق نفسه.</p>
  <figure class="keep">{TREE[0]}<figcaption>شكل (1): شجرة القرار (تُقرأ من اليمين إلى اليسار)</figcaption></figure>
  <h2>5.5 تطبيق النموذج على طلبات افتراضية</h2>
  <table><caption>جدول (7): قرارات النموذج على 12 طلبًا افتراضيًا</caption>
    <tr><th>الرقم</th><th>المتقدم</th><th>الراتب</th><th>المبلغ</th><th>الاستقطاع</th><th>الدرجة</th><th>القاعدة</th><th>القرار</th><th>المبلغ المعروض</th></tr>
    {sample_rows(f)}
  </table>
  <p>من 12 طلبًا: <b>{f["approve"]}</b> مقبولة، و<b>{f["reduce"]}</b> بمبلغ أقل، و<b>{f["committee"]}</b> بانتظار اللجنة،
  و<b>{f["reject"]}</b> مرفوضة، وكل قاعدة من القواعد السبع انطبقت على طلب واحد على الأقل.</p>
</section>"""


def digital() -> str:
    return f"""
<section class="chapter">
  <h1>6. النموذج الرقمي وشرح القرار (XAI)</h1>
  <h2>6.1 المنصة</h2>
  <p>بُنيت منصة ويب عربية (من اليمين لليسار) باسم «ميزان» وهوية بصرية خاصة بها (رمز الميزان، وألوان الكحلي والتركوازي
  والذهبي)، ونُشرت على Streamlit Community Cloud:</p>
  <p style="text-align:center"><a class="link-btn" href="{PLATFORM_URL}">فتح منصة ميزان</a><br>
  <a href="{PLATFORM_URL}">{PLATFORM_URL}</a></p>
  <p>تتكون المنصة من خمس صفحات: <b>اتخاذ القرار</b>، و<b>شجرة القرار</b>، و<b>جدول القرار</b> (المختصر والكامل)،
  و<b>كل الطلبات</b>، و<b>عن النظام</b>. وفي الشريط الجانبي «سياسة جهة التمويل»: حدود الاستقطاع، وأدنى درجة ائتمانية،
  وأدنى مدة خدمة، وصلاحية الموظف، ونسبة الربح، ويتغير القرار مباشرة عند تغييرها.</p>
  <h2>6.2 كيف تحقق المنصة المتطلبات</h2>
  <table>
    <tr><th>المتطلب</th><th>ما تقدمه المنصة</th></tr>
    <tr><td>إدخال البيانات</td><td>اختيار طلب من 12 مثالًا افتراضيًا (تُملأ قيمه تلقائيًا ويمكن تعديلها) أو إدخال طلب جديد، مع التحقق من صحة القيم (المدة حتى 60 شهرًا، الدرجة بين 300 و900، لا قيم سالبة).</td></tr>
    <tr><td>القرار الفوري</td><td>بطاقة ملونة تظهر مع كل تعديل: النتيجة (مقبول، مقبول بمبلغ أقل، بانتظار اللجنة، مرفوض)، والإجراءات، ورقم القاعدة، والقسط، ونسبة الاستقطاع، والمبلغ المعروض.</td></tr>
    <tr><td>التجربة التفاعلية</td><td>تعديل أي قيمة أو أي حد من سياسة الجهة يغيّر القرار فورًا؛ وصفحة «كل الطلبات» تطبق النموذج على الأمثلة كلها.</td></tr>
    <tr><td>شرح القرار عند الطلب (XAI)</td><td>زر «لماذا هذا القرار؟» يعرض أربعة أجزاء (الشكلان 3 و4).</td></tr>
  </table>
  {fig("app-rule.png", "شكل (2): إدخال طلب «نورة» والقرار الفوري: عرض مبلغ أقل مع رفع الطلب للجنة الائتمان (القاعدة 4)", "85%")}
  <h2>6.3 شرح القرار (XAI)</h2>
  <p>الشرح يُبنى من الشروط والقواعد نفسها التي اتُّخذ بها القرار، فهو مطابق دائمًا لما قرره النظام:</p>
  <ol>
    <li><b>الشروط وقيمها:</b> لكل شرط سؤاله، والأرقام التي حُسب منها (القسط، ونسبة الاستقطاع والحد، والدرجة، ومدة الخدمة)،
    وإجابته، وهل أثّر في القرار أم كان «—» في هذه القاعدة.</li>
    <li><b>القاعدة التي انطبقت:</b> بصيغة IF … THEN، مع تظليل عمودها في جدول القرار.</li>
    <li><b>مسار القرار في الشجرة:</b> الفروع التي مر بها القرار مرسومة بخط عريض.</li>
    <li><b>ما الذي يغيّر القرار؟</b> لكل شرط مؤثر: لو تغيرت إجابته، ما القاعدة التي ستنطبق (تفسير مضاد للواقع، Counterfactual)،
    وهذا يخبر العميل المرفوض بما يحتاج تحسينه.</li>
  </ol>
  {fig("app-why-1.png", "شكل (3): شرح قرار طلب «خالد»: الشروط وأرقامها، والقاعدة 1 مظللة في جدول القرار", "85%")}
  {fig("app-why-2.png", "شكل (4): مسار القرار في الشجرة، وما الذي يغيّر القرار", "80%")}
  {fig("app-batch.png", "شكل (5): صفحة «كل الطلبات»: ملخص القرارات على الطلبات الافتراضية", "80%")}
  <h2>6.4 أدوات البناء</h2>
  <ul>
    <li><b>Claude Code:</b> أداة برمجة (من أدوات الذكاء الاصطناعي التوليدي المقترحة في متطلبات دراسة الحالة) استُخدمت في كتابة كود المنصة
    واختباراته فقط. المنصة نفسها لا تحتوي أي ذكاء اصطناعي: القرار والشرح من القواعد.</li>
    <li><b>Python و Streamlit:</b> لغة المنصة وإطار الواجهة. <b>GitHub:</b> حفظ الكود. <b>Streamlit Community Cloud:</b> النشر المجاني.</li>
    <li><b>pytest:</b> 40 اختبارًا آليًا تتحقق من كل قاعدة، ومن حدود الشروط، ومن أن المبلغ المعروض يقع فعلًا ضمن حد الاستقطاع،
    ومن تطابق الشجرة مع الجدول في الحالات الـ 16.</li>
  </ul>
</section>"""


def critical(f: dict) -> str:
    turki = f["decisions"]["APP-011"]
    return f"""
<section class="chapter">
  <h1>7. التفكير الناقد</h1>
  <h2>7.1 مدى دقة النظام</h2>
  <p>النظام <b>دقيق في تنفيذ القواعد</b>: نفس المدخلات تعطي نفس القرار دائمًا، وتتحقق 40 اختبارًا آليًا من كل قاعدة ومن الحدود
  (مثل أن نسبة 33.33% بالضبط مقبولة وما فوقها لا، وأن 150,000 ريال ضمن الصلاحية و150,001 تحتاج لجنة)، ومن أن كل حالة من
  الـ 16 تقع تحت قاعدة واحدة، وأن الشجرة تصل لنفس قاعدة الجدول، وأن المبلغ الأقل المعروض يجتاز شرط الاستقطاع فعلًا.</p>
  <p>لكن دقة <b>القرار نفسه</b> تعتمد على صحة البيانات والحدود. مثال: «{e(turki.applicant.name)}» يحقق شروط عرض مبلغ أقل،
  لكن المبلغ الممكن {explain.money(turki.measures.max_amount)} ريال فقط، وهو دون الحد الأدنى للتمويل (5,000 ريال)، فالقاعدة
  تقول «اعرض مبلغًا أقل» بينما الواقع أن الطلب لا يمكن تمويله. عالجت المنصة ذلك بتنبيه واضح، لكنه يكشف أن الجدول يحتاج
  شرطًا خامسًا في نسخة لاحقة.</p>
  <h2>7.2 نقاط القوة</h2>
  <ul>
    <li>التزام آلي بحدود البنك المركزي السعودي لنسبة الاستقطاع ومدة التمويل.</li>
    <li>شفافية كاملة: كل قرار يُشرح بالأرقام والقاعدة، ويستطيع العميل معرفة ما يغيّر القرار.</li>
    <li>توحيد القرار وسرعته: لا يختلف باختلاف الموظف، ويظهر فورًا.</li>
    <li>رقابة بشرية: المبالغ الكبيرة والحالات الحدية (خدمة قصيرة) تذهب للجنة الائتمان ولا يحسمها النظام وحده.</li>
    <li>لا يستخدم أي صفة شخصية (الجنس، الجنسية، العمر، المنطقة)، بل معايير مالية فقط.</li>
    <li>سهولة التعديل وبلا تكلفة تشغيل ولا أنظمة خارجية.</li>
  </ul>
  <h2>7.3 نقاط الضعف</h2>
  <ul>
    <li>نسبة الربح ثابتة (Flat) بتبسيط، بينما الجهات تحسب معدل النسبة السنوي (APR) وقد تختلف الأقساط قليلًا.</li>
    <li>لا يتحقق من صحة المدخلات (تعريف الراتب، تقرير السجل الائتماني)؛ القرار صحيح بقدر صحة البيانات.</li>
    <li>لا يغطي أصحاب الأعمال الحرة ومن لهم دخل إضافي، ولا يأخذ في الحساب إجمالي الالتزامات بما فيها التمويل العقاري.</li>
    <li>الشروط ثنائية بحدود حادة: درجة 599 تُرفض و600 تُقبل، رغم أن الفرق بينهما لا يذكر في المخاطرة.</li>
  </ul>
  <h2>7.4 احتمالية وجود أخطاء أو تحيز في القرار</h2>
  <ul>
    <li><b>تحيز ضد حديثي التوظيف:</b> شرط 12 شهرًا يضر الخريجين ومن انتقلوا لوظيفة أفضل، حتى لو كانت رواتبهم عالية وجهة عملهم مستقرة.</li>
    <li><b>تحيز السجل الائتماني:</b> من ليس له تاريخ ائتماني قد تكون درجته منخفضة دون أن يكون متعثرًا، فيُرفض بسبب قلة البيانات لا سوء السداد.</li>
    <li><b>حدود اختيرت بالتقدير:</b> الدرجة 600 والصلاحية 150,000 ريال ليست مبنية على بيانات تعثر فعلية، وقد تكون متشددة أو متساهلة.</li>
    <li><b>خطأ القواعد المكتوبة:</b> أي حالة لم تُكتب لها قاعدة (مبلغ معروض دون الحد الأدنى، عميل على وشك التقاعد) لن يتعامل معها النظام بشكل صحيح.</li>
  </ul>
  <h2>7.5 كيف يمكن تحسين النظام</h2>
  <ul>
    <li>إضافة شرط خامس: «هل المبلغ الممكن ≥ الحد الأدنى للتمويل؟» لتصحيح الحالة التي كشفتها الاختبارات.</li>
    <li>حساب القسط بمعدل النسبة السنوي (APR) وإضافة حد إجمالي الالتزامات (45% و55%) الوارد في تعليمات البنك المركزي.</li>
    <li>مسار خاص لحديثي التوظيف في جهات حكومية أو شركات كبرى، ولمن ليس لهم سجل ائتماني (منطقة رمادية تُرفع للجنة بدل الرفض).</li>
    <li>ربط المنصة بتقرير السجل الائتماني ونظام الرواتب آليًا بدل الإدخال اليدوي.</li>
    <li>حفظ سجل لكل قرار (المدخلات والقاعدة والنتيجة) ومراجعة الحدود كل ربع سنة بناءً على نسب التعثر الفعلية.</li>
  </ul>
</section>"""


def references() -> str:
    refs = [
        "Dennis, A., Wixom, B. H., &amp; Roth, R. M. (2019). <i>Systems analysis and design</i> (7th ed.). Wiley.",
        "Valacich, J. S., &amp; George, J. F. (2020). <i>Modern systems analysis and design</i> (9th ed.). Pearson.",
        "Thomas, L. C., Crook, J., &amp; Edelman, D. (2017). <i>Credit scoring and its applications</i> (2nd ed.). SIAM.",
        "Barredo Arrieta, A., Díaz-Rodríguez, N., Del Ser, J., Bennetot, A., Tabik, S., Barbado, A., ... Herrera, F. (2020). "
        "Explainable Artificial Intelligence (XAI): Concepts, taxonomies, opportunities and challenges toward responsible AI. "
        "<i>Information Fusion, 58</i>, 82–115. https://doi.org/10.1016/j.inffus.2019.12.012",
        "Streamlit. (2026). <i>Streamlit documentation</i>. https://docs.streamlit.io",
        "Anthropic. (2026). <i>Claude Code</i> [Software development tool]. https://www.anthropic.com/claude-code",
    ]
    ar = [
        "البنك المركزي السعودي. (د.ت.). <i>مبادئ التمويل المسؤول للأفراد</i>. https://rulebook.sama.gov.sa",
        "جامعة القصيم، كلية الأعمال والاقتصاد. (1448هـ). <i>تحليل وتصميم الأعمال 1 (نما 364): الفصل السابع، "
        "النمذجة المنطقية</i> [شرائح المقرر].",
    ]
    lis = "".join(f'<li style="direction:ltr;text-align:left">{r}</li>' for r in refs)
    ar_lis = "".join(f"<li>{r}</li>" for r in ar)
    return f"""
<section class="chapter">
  <h1>8. المراجع</h1>
  <p>وُثقت المراجع بأسلوب APA (الإصدار السابع).</p>
  <ul>{ar_lis}</ul>
  <ul style="direction:ltr;padding-left:1.3rem;padding-right:0">{lis}</ul>
</section>"""


def links() -> str:
    return f"""
<section>
  <h1 style="margin-top:1.4rem">9. المرفقات والروابط الرقمية</h1>
  <table>
    <tr><th style="width:30%">المرفق</th><th>الرابط</th></tr>
    <tr><td>رابط المنصة الإلكترونية</td><td><a class="link-btn" href="{PLATFORM_URL}">فتح منصة ميزان</a><br>
      <a href="{PLATFORM_URL}">{PLATFORM_URL}</a></td></tr>
    <tr><td>الكود المصدري للمنصة (GitHub)</td><td><a href="{REPO_URL}">{REPO_URL}</a></td></tr>
  </table>
</section>"""


def page(body: str) -> str:
    css = (HERE / "fonts.css").read_text(encoding="utf-8") + (HERE / "report.css").read_text(encoding="utf-8")
    return (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            f"<title>دراسة حالة MIS364 - ميزان</title><style>{css}</style></head><body>{body}</body></html>")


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
