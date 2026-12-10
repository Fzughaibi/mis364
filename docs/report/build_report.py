"""Build the MIS364 case-study report for «وافي»: docs/report/report.html -> docs/report_mis364.pdf (+ .docx).

Run from the project root:  python3 docs/report/build_report.py
Needs: node + playwright (Chromium), `npm install` in the project root and in docs/report, pandoc, python-docx.
Every table and number comes from the platform's own code (docs/report/export_model.ts), so the report
and the platform always agree. Screenshots: docs/report/screenshots.cjs. Platform link: env WAFI_URL.
"""

from __future__ import annotations

import json
import os
import subprocess
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

PLATFORM_URL = os.environ.get("WAFI_URL", "").strip()
REPO_URL = "https://github.com/Fzughaibi/mis364"
STUDENT = "فيصل الزغيبي"
STUDENT_ID = "421111496"
OUT_PDF = ROOT / "docs" / "report_mis364.pdf"
OUT_DOCX = ROOT / "docs" / "report_mis364.docx"
TREE: list[str] = [""]  # the tree figure: inline SVG for the PDF, a PNG for Word
YN = {"Y": "نعم", "N": "لا", "-": "—"}
STATUS = {"approved": "مقبول مبدئيًا", "review": "تحت المراجعة", "rejected": "مرفوض"}
SECTOR = {"gov": "حكومي", "private": "خاص", "retired": "متقاعد"}

M = json.loads(subprocess.run(["npx", "tsx", "docs/report/export_model.ts"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout)
D = M["defaults"]


def e(text: object) -> str:
    return escape(str(text))


def money(x: float) -> str:
    return f"{x:,.0f}" if float(x).is_integer() else f"{x:,.2f}"


def pct(r: float | None) -> str:
    return "—" if r is None else f"{r * 100:.2f}".rstrip("0").rstrip(".") + "%"


def link() -> str:
    if PLATFORM_URL:
        return f'<a href="{PLATFORM_URL}">{PLATFORM_URL}</a>'
    return '<mark>[يُضاف رابط المنصة بعد النشر]</mark>'


def link_btn() -> str:
    href = PLATFORM_URL or "#"
    return f'<a class="link-btn" href="{href}">فتح منصة وافي</a><br>{link()}'


def fig(src: str, caption: str, width: str = "100%") -> str:
    return f'<figure><img src="assets/{src}" style="width:{width}"><figcaption>{caption}</figcaption></figure>'


# --- model tables -----------------------------------------------------------------

def simplified_table_html() -> str:
    rules = M["rules"]
    head = "".join(f'<th class="c">{r["number"]}</th>' for r in rules)
    rows = [f'<tr><th class="stub">القواعد</th>{head}</tr>',
            f'<tr class="sec"><td colspan="{len(rules) + 1}" class="stub">الشروط (Conditions)</td></tr>']
    for i, c in enumerate(M["conditions"]):
        cells = "".join(f'<td>{YN[r["pattern"][i]]}</td>' for r in rules)
        rows.append(f'<tr><td class="stub"><b>{c["id"]}</b> {e(c["question"])}</td>{cells}</tr>')
    rows.append(f'<tr class="sec"><td colspan="{len(rules) + 1}" class="stub">الإجراءات (Actions)</td></tr>')
    for a in M["actions"]:
        cells = "".join(f'<td>{"✕" if a["id"] in r["actions"] else ""}</td>' for r in rules)
        rows.append(f'<tr><td class="stub"><b>{a["id"]}</b> {e(a["label"])}</td>{cells}</tr>')
    return f'<table class="dt"><caption>جدول (6): جدول القرار المختصر (6 قواعد)</caption>{"".join(rows)}</table>'


def full_table_html() -> str:
    cols = M["full"]
    rule_actions = {r["number"]: r["actions"] for r in M["rules"]}
    head = "".join(f'<th class="c">{c["number"]}</th>' for c in cols)
    imp = lambda c: ' class="imp"' if c["impossible"] else ""  # noqa: E731
    rows = [f'<tr><th class="stub">الحالة</th>{head}</tr>']
    for cond in M["conditions"]:
        cid = cond["id"]
        rows.append(f'<tr><td class="stub"><b>{cid}</b></td>'
                    + "".join(f'<td{imp(c)}>{"ن" if c["values"][cid] else "ل"}</td>' for c in cols) + "</tr>")
    for a in M["actions"]:
        cells = "".join(f'<td{imp(c)}>{"" if c["impossible"] else ("✕" if a["id"] in rule_actions[c["rule"]] else "")}</td>'
                        for c in cols)
        rows.append(f'<tr><td class="stub"><b>{a["id"]}</b></td>{cells}</tr>')
    rows.append('<tr class="sec"><td class="stub">القاعدة</td>'
                + "".join(f'<td{imp(c)}>{"✗" if c["impossible"] else c["rule"]}</td>' for c in cols) + "</tr>")
    return (f'<table class="dt full"><caption>جدول (5): جدول القرار الكامل (2⁵ = 32 حالة؛ ن = نعم، ل = لا، '
            f'✗ = حالة مستحيلة)</caption>{"".join(rows)}</table>')


def tree_dot() -> str:
    conds = {c["id"]: c["short"] for c in M["conditions"]}
    labels = {r["number"]: " + ".join(a["label"] for a in M["actions"] if a["id"] in r["actions"]) for r in M["rules"]}
    fill = {1: "#F8E3E1", 2: "#F8E3E1", 3: "#F8E3E1", 4: "#FBEFD5", 5: "#FBEFD5", 6: "#E3F1E8"}
    lines = ['digraph G { rankdir=TB; nodesep=0.5; ranksep=0.35;',
             'node [fontname="Plex Arabic", fontsize=13, shape=box, style="rounded,filled", fillcolor="#FFFFFF", '
             'color="#12302D", penwidth=1.4]; edge [fontname="Plex Arabic", fontsize=12, color="#5D6662"];']
    for cid, text in conds.items():
        lines.append(f'{cid} [label="{cid}: {text}", shape=box, style="rounded,filled,bold", fillcolor="#F6F4EF", group=main];')
    for n, text in labels.items():
        lines.append(f'R{n} [label="القاعدة {n}\\n{text}", fillcolor="{fill[n]}"' + (', group=main' if n == 6 else '') + '];')
    tree = M["tree"]
    for i, node in enumerate(tree):
        nxt = tree[i + 1]["cond"] if i + 1 < len(tree) else "R6"
        lines.append(f'{node["cond"]} -> {nxt} [label=" نعم ", penwidth=1.6, color="#1F6B45", fontcolor="#1F6B45"];')
        lines.append(f'{node["cond"]} -> R{node["noRule"]} [label=" لا ", color="#A3302A", fontcolor="#A3302A"];')
        lines.append(f'{{rank=same; {nxt}; R{node["noRule"]};}}')
    lines.append("}")
    return "\n".join(lines)


def tree_svg() -> str:
    svg = subprocess.run(["node", str(HERE / "render_tree.cjs")], input=tree_dot(), capture_output=True, text=True,
                         check=True, cwd=HERE).stdout
    return svg[svg.index("<svg"):]


def sample_rows() -> str:
    out = []
    for s in M["samples"]:
        i = s["input"]
        out.append(f'<tr><td class="c">{s["id"]}</td><td>{SECTOR[i["sector"]]}</td><td class="c">{money(i["income"])}</td>'
                   f'<td class="c">{money(i["obligations"])}</td><td class="c">{i["serviceMonths"]}</td>'
                   f'<td class="c">{money(i["amount"])} / {i["termMonths"]}</td><td class="c">{money(s["installment"])}</td>'
                   f'<td class="c">{pct(s["dbr"])}</td><td class="c">{s["rule"]}</td><td>{STATUS[s["status"]]}</td></tr>')
    return "".join(out)


def count(status: str) -> int:
    return sum(1 for s in M["samples"] if s["status"] == status)


# --- sections ---------------------------------------------------------------------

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
    <div class="title">«وافي»: نظام دعم قرار قبول طلبات التمويل الشخصي</div>
    <div class="sub">نموذج منطقي (جدول قرار وشجرة قرار) ومنصة رقمية تشرح سبب كل قرار (XAI)</div>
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
  <p>تتناول هذه الدراسة قرار قبول طلبات التمويل الشخصي في جهة تمويل (حالة افتراضية). حُوِّلت سياسة الجهة وحدود
  البنك المركزي السعودي إلى <b>خمسة شروط</b> تُفحص بالترتيب: كفاية الراتب، والحد الأدنى لمدة العمل، ونسبة الاستقطاع من
  الراتب، وقرب النسبة من الحد، والاستقرار الوظيفي (12 شهرًا)، و<b>خمسة إجراءات</b>: القبول المبدئي، والتحويل للمراجعة،
  وطلب كشف حساب، والرفض، وعرض أقصى مبلغ ممكن. بُني جدول قرار كامل من 32 حالة (منها 14 حالة مستحيلة منطقيًا) اختُصر إلى
  <b>6 قواعد</b>، وشجرة قرار مكافئة له، ثم نُفِّذ النموذج في منصة ويب عربية باسم «وافي» قائمة على القواعد فقط: يُدخل المتقدم
  بياناته فيظهر القرار فورًا أثناء الكتابة، ويضغط «لماذا هذا القرار؟» فيرى فحص الشروط بأرقامها، والقاعدة التي انطبقت
  مظللة في الجدول، ومسارها في الشجرة، وما الذي يغيّر القرار. ويراجع محلل الائتمان الطلبات ويعتمدها أو يطلب مستندات أو
  يرفضها، ويعدّل حدود القواعد بإصدارات موثقة في سجل تدقيق.</p>
  <div class="note">رابط المنصة: {link()}</div>
</section>"""


def problem() -> str:
    return """
<section class="chapter">
  <h1>1. تعريف المشكلة</h1>
  <h2>1.1 نبذة عن النظام محل الدراسة</h2>
  <p>جهة تمويل (حالة افتراضية) تقدم التمويل الشخصي لموظفي القطاعين الحكومي والخاص وللمتقاعدين، لمدة تصل إلى 60 شهرًا،
  ويُسدَّد بأقساط شهرية من الراتب. يقدّم العميل طلبه بالراتب والالتزامات الشهرية الحالية ومدة العمل والمبلغ والمدة، ثم
  يراجعه محلل الائتمان ويقرر: هل يُقبل؟ أم يحتاج مراجعة ومستندات؟ أم يُرفض؟</p>
  <p>تقترح الدراسة نظام «وافي» لدعم هذا القرار بأسلوب <b>النمذجة المنطقية</b> (الفصل السابع): تحويل السياسة إلى شروط
  وقواعد واضحة تُطبَّق آليًا على كل طلب وتُشرح للعميل وللمحلل، مع بقاء القرار النهائي في الحالات الحدية بيد المحلل.</p>
  <h2>1.2 المشكلة</h2>
  <p>القرار اليدوي بطيء ويختلف باختلاف الموظف: قد يُقبل طلب يتجاوز قسطه الحد النظامي من الراتب فيتعثر العميل وتخالف الجهة
  التعليمات، وقد يُرفض عميل كان يمكن قبوله بمبلغ أقل دون أن يُعرض عليه ذلك. والعميل لا يعرف أهليته قبل التقديم، ولا يعرف
  غالبًا <b>لماذا</b> رُفض أو أُجّل طلبه، والمدقق لا يجد أثرًا مكتوبًا للقاعدة التي طُبّقت ولا لمن غيّر القرار.</p>
  <h2>1.3 القرار المطلوب اتخاذه</h2>
  <div class="note">لكل طلب تمويل شخصي: <b>هل يُقبل مبدئيًا، أم يُحوَّل للمراجعة (مع طلب مستندات عند الحاجة)، أم يُرفض
  (مع عرض أقصى مبلغ ممكن إن كان السبب ارتفاع القسط)؟</b> ولماذا؟</div>
</section>"""


def evidence() -> str:
    s6, s7 = M["samples"][5], M["samples"][6]
    return f"""
<section class="chapter">
  <h1>2. الأدلة وتحديد الشروط</h1>
  <h2>2.1 الأدلة على وجود المشكلة</h2>
  <ul>
    <li><b>قيد نظامي ملزم:</b> تنص مبادئ الإقراض المسؤول لعملاء الأفراد الصادرة عن البنك المركزي السعودي على ألا يتجاوز
    مجموع الأقساط المستقطعة من الراتب 33.33% للموظف و25% للمتقاعد، وألا تزيد مدة التمويل الشخصي على 60 شهرًا.</li>
    <li><b>الحساب ليس بديهيًا:</b> طلب بمبلغ {money(s6["input"]["amount"])} ريال لراتب {money(s6["input"]["income"])} ريال
    على 60 شهرًا يبدو معقولًا، لكن قسطه مع الالتزامات الحالية يبلغ {pct(s6["dbr"])} من الراتب، فيُرفض، والأصح أن يُعرض على
    العميل أقصى مبلغ ممكن وهو {money(s6["maxAmount"])} ريال.</li>
    <li><b>حالات حدية تحتاج حكمًا بشريًا:</b> طلب نسبته {pct(s7["dbr"])} ضمن الحد نظاميًا لكنه قريب جدًا منه؛ أي زيادة
    في التزامات العميل تُخرجه عن الحد، فالأنسب تحويله للمحلل لا قبوله آليًا.</li>
    <li><b>تعدد العوامل:</b> القرار يجمع الراتب والالتزامات ومدة العمل والقطاع والمبلغ والمدة، ومع خمسة شروط ثنائية توجد
    32 تركيبة، فيسهل أن يختلف قرار موظف عن آخر في الحالة نفسها.</li>
    <li><b>غياب التفسير والأثر:</b> العميل يستحق معرفة السبب، والمدقق يحتاج معرفة القاعدة وإصدار السياسة ومن اتخذ القرار اليدوي.</li>
  </ul>
  <h2>2.2 المتغيرات (المدخلات)</h2>
  <table><caption>جدول (1): المتغيرات التي يدخلها المتقدم</caption>
    <tr><th>المتغير</th><th>المعنى</th><th>الوحدة / القيم</th></tr>
    <tr><td>الراتب الشهري الإجمالي (أو المعاش)</td><td>الدخل الذي تُحسب منه نسبة الاستقطاع</td><td>ريال</td></tr>
    <tr><td>الالتزامات الشهرية الحالية</td><td>مجموع الأقساط القائمة</td><td>ريال</td></tr>
    <tr><td>مدة العمل لدى الجهة الحالية</td><td>مؤشر الاستقرار الوظيفي</td><td>شهر</td></tr>
    <tr><td>جهة العمل</td><td>تحدد الحد الأدنى لمدة العمل وحد الاستقطاع</td><td>حكومي / خاص / متقاعد</td></tr>
    <tr><td>مبلغ التمويل المطلوب</td><td>أصل التمويل</td><td>ريال (1,000 على الأقل)</td></tr>
    <tr><td>مدة السداد</td><td>عدد الأقساط</td><td>6 – 60 شهرًا</td></tr>
  </table>
  <p>ومنها يحسب النظام (بهامش ربح ثابت {pct(D["annualRate"])} سنويًا): <b>المعامل</b> = 1 + {pct(D["annualRate"])} × المدة ÷ 12،
  و<b>القسط</b> = المبلغ × المعامل ÷ المدة، و<b>نسبة الاستقطاع</b> = (الالتزامات + القسط) ÷ الراتب، و<b>أقصى قسط</b> =
  الحد × الراتب − الالتزامات، و<b>أقصى مبلغ</b> = أقصى قسط × المدة ÷ المعامل (مقرّبًا لأقل 100 ريال).</p>
  <h2>2.3 الشروط التي تؤثر في القرار</h2>
  <table><caption>جدول (2): الشروط وقيمها الافتراضية (يعدّلها المحلل في المنصة)</caption>
    <tr><th>الرمز</th><th>الشرط</th><th>طريقة الحساب</th><th>المصدر</th></tr>
    <tr><td>C1</td><td>الراتب كافٍ</td><td>الراتب ≥ {money(D["minIncome"])} ريال</td><td>سياسة الجهة</td></tr>
    <tr><td>C2</td><td>مدة العمل ≥ الحد الأدنى للقطاع</td><td>≥ {D["minServiceGov"]} أشهر (حكومي)، ≥ {D["minServicePrivate"]} أشهر (خاص)، أو متقاعد</td><td>سياسة الجهة</td></tr>
    <tr><td>C3</td><td>نسبة الاستقطاع ضمن الحد</td><td>≤ 33.33% للموظف، ≤ 25% للمتقاعد</td><td>البنك المركزي السعودي</td></tr>
    <tr><td>C4</td><td>النسبة بعيدة عن الحد</td><td>النسبة ≤ الحد − {pct(D["reviewMargin"])} (خارج آخر 3 نقاط قبل الحد)</td><td>سياسة الجهة</td></tr>
    <tr><td>C5</td><td>الاستقرار الوظيفي</td><td>مدة العمل ≥ {D["reviewServiceMonths"]} شهرًا، أو متقاعد</td><td>سياسة الجهة</td></tr>
  </table>
  <p>كل شرط له قيمتان (نعم / لا)، فعدد التركيبات 2⁵ = 32. والشروط <b>مرتبة</b>: أول شرط لا يتحقق يحدد القرار.</p>
</section>"""


def outcomes() -> str:
    return """
<section class="keep-all">
  <h1 style="margin-top:1.2rem">3. تحديد النتائج (القرارات الممكنة)</h1>
  <table><caption>جدول (3): الإجراءات الممكنة</caption>
    <tr><th>الرمز</th><th>الإجراء</th><th>متى يُستخدم</th></tr>
    <tr><td>A1</td><td>قبول مبدئي</td><td>كل الشروط متحققة</td></tr>
    <tr><td>A2</td><td>تحويل للمراجعة</td><td>النسبة قريبة من الحد، أو مدة العمل أقل من سنة</td></tr>
    <tr><td>A3</td><td>طلب كشف حساب 3 أشهر</td><td>مدة العمل أقل من 12 شهرًا (للتحقق من انتظام الراتب)</td></tr>
    <tr><td>A4</td><td>رفض الطلب</td><td>الراتب أقل من الحد، أو مدة العمل أقل من الحد الأدنى، أو النسبة فوق الحد</td></tr>
    <tr><td>A5</td><td>عرض أقصى مبلغ ممكن</td><td>مع الرفض بسبب النسبة: يُعرض على العميل المبلغ الذي يجعل قسطه ضمن الحد</td></tr>
  </table>
  <p>فتكون الحالة الآلية للطلب واحدة من ثلاث: <b>مقبول مبدئيًا</b> (A1)، أو <b>تحت المراجعة</b> (A2، وقد يصحبها A3)،
  أو <b>مرفوض</b> (A4، وقد يصحبها A5). ثم يتخذ المحلل قرارًا يدويًا منفصلًا: <b>اعتماد</b> أو <b>طلب مستندات</b> أو <b>رفض</b>.</p>
</section>"""


def alternatives() -> str:
    rows = [
        ("1. الاستمرار في المراجعة اليدوية", "لا تكلفة إضافية؛ يستفيد من خبرة المحلل",
         "بطيء؛ غير موحد؛ احتمال خطأ في حساب نسبة الاستقطاع؛ لا تفسير مكتوب ولا أثر للتدقيق"),
        ("2. حاسبة نسبة استقطاع في جدول بيانات", "بسيطة وسريعة؛ تمنع تجاوز الحد النظامي",
         "تعالج شرطًا واحدًا؛ لا تنظر لمدة العمل أو الحالات الحدية؛ لا تعطي قرارًا ولا تحفظ الطلبات"),
        ("3. نموذج تقييم ائتماني إحصائي (Scorecard)", "يقدّر احتمال التعثر بدقة عند توفر بيانات كثيرة",
         "يحتاج بيانات تعثر تاريخية كبيرة؛ مكلف في البناء والتحديث؛ أصعب في الشرح للعميل والمدقق"),
        ("4. نموذج قرار منطقي (جدول + شجرة) في منصة شارحة مع مراجعة بشرية",
         "يلتزم بالحدود النظامية آليًا؛ نفس المدخلات تعطي نفس القرار؛ كل قرار يُشرح بقاعدة؛ الحالات الحدية للمحلل؛ "
         "سجل تدقيق وإصدارات للقواعد؛ تكلفة منخفضة",
         "يعتمد على جودة الحدود المختارة؛ لا يقدّر احتمال التعثر؛ لا يغطي ما لم يُكتب في القواعد"),
    ]
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f"""
<section class="chapter">
  <h1>4. بدائل الحل واختيار البديل المناسب</h1>
  <table><caption>جدول (4): بدائل الحل وإيجابياتها وسلبياتها</caption>
    <tr><th style="width:28%">البديل</th><th>الإيجابيات</th><th>السلبيات</th></tr>{body}</table>
  <h2>4.1 البديل المختار</h2>
  <p>اخترنا <b>البديل الرابع</b> لأنه يعالج أسباب المشكلة مباشرة: يطبق حد الاستقطاع النظامي في كل طلب، ويجمع الشروط
  الخمسة في قرار واحد موحد (وهو ما ينقص البديل الثاني)، ويشرح كل قرار بقاعدة دون الحاجة لبيانات تعثر تاريخية (وهو ما ينقص
  البديل الثالث)، ويُبقي الحكم البشري في الحالات الحدية (وهي ميزة البديل الأول) مع توثيقه. ويمكن لاحقًا إضافة درجة ائتمانية
  إحصائية شرطًا إضافيًا في الجدول نفسه.</p>
  <h2>4.2 كيفية التنفيذ</h2>
  <ol>
    <li>اعتماد الشروط والحدود مع إدارة الائتمان والالتزام (حدود البنك المركزي، الحد الأدنى للراتب ولمدة العمل، هامش المراجعة).</li>
    <li>بناء جدول القرار الكامل واختصاره وبناء الشجرة، والتحقق من أنهما كاملان وغير متعارضين (القسم 5).</li>
    <li>بناء المنصة: محرك القرار، وواجهة المتقدم مع الشرح، ولوحة المحلل، وصفحة تعديل القواعد، وسجل التدقيق (القسم 6).</li>
    <li>اختبار المحرك آليًا على كل قاعدة وعلى الحدود، وتجربة المنصة بطلبات افتراضية تغطي القواعد الست.</li>
    <li>تشغيل تجريبي بالتوازي مع القرار اليدوي لمدة شهر، ومقارنة القرارات المختلفة ومراجعة أسبابها، ثم ضبط الحدود.</li>
    <li>ربط المنصة لاحقًا بمصادر التحقق من الراتب والسجل الائتماني، ومراجعة الحدود دوريًا بناءً على نسب التعثر الفعلية.</li>
  </ol>
</section>"""


def logical_model() -> str:
    reasons = "".join(f'<tr><td class="c">{r["number"]}</td><td dir="ltr" class="c">'
                      + " ∧ ".join(f'{M["conditions"][i]["id"]}={p}' for i, p in enumerate(r["pattern"]) if p != "-")
                      + f'</td><td>{" + ".join(r["actions"])}</td><td>{e(r["reason"])}</td></tr>' for r in M["rules"])
    merged = {r["number"]: sum(1 for c in M["full"] if not c["impossible"] and c["rule"] == r["number"]) for r in M["rules"]}
    impossible = sum(1 for c in M["full"] if c["impossible"])
    return f"""
<section class="chapter">
  <h1>5. بناء النموذج المنطقي</h1>
  <h2>5.1 وصف العملية بالإنجليزية المهيكلة (Structured English)</h2>
<pre>FOR EACH application DO
    factor      = 1 + annual_rate * term / 12
    installment = amount * factor / term
    limit       = 25% IF retired ELSE 33.33%
    dbr         = (obligations + installment) / income
    IF income &lt; 3000                                   -- C1 = N
        reject (A4)                                     -- rule 1
    ELSE IF NOT retired AND service &lt; min_service      -- C2 = N (gov 3, private 6)
        reject (A4)                                     -- rule 2
    ELSE IF dbr &gt; limit                                 -- C3 = N
        reject (A4) AND show max amount (A5)            -- rule 3
    ELSE IF dbr &gt; limit - 3 points                      -- C4 = N
        send to review (A2)                             -- rule 4
    ELSE IF NOT retired AND service &lt; 12                -- C5 = N
        send to review (A2) AND ask for statement (A3)  -- rule 5
    ELSE
        approve (A1)                                    -- rule 6
END FOR</pre>
  <h2>5.2 جدول القرار الكامل</h2>
  <p>بدأنا بالجدول الكامل: كل تركيبات الشروط الخمسة (32 عمودًا)، ولكل عمود إجراءاته. وفيه <b>{impossible} حالة مستحيلة</b>
  منطقيًا (مظللة): لا يمكن أن تكون النسبة «بعيدة عن الحد» وهي فوقه (C4 = نعم مع C3 = لا)، ومن عمل 12 شهرًا تجاوز حتمًا الحد
  الأدنى لأي قطاع (C5 = نعم مع C2 = لا).</p>
  {full_table_html()}
  <h2>5.3 اختصار جدول القرار</h2>
  <p>طبقنا خطوات الاختصار في المقرر: حذفنا الحالات المستحيلة، ثم دمجنا الأعمدة التي تعطي الإجراءات نفسها ووضعنا «—» مكان
  الشرط الذي لا يغيّر القرار. فلما كان الترتيب يجعل أول شرط فاشل هو الحاسم، صار كل شرط بعده بلا أثر:</p>
  <ul>
    <li>C1 = لا ⇐ رفض مهما كانت بقية الشروط: اندمجت {merged[1]} أعمدة ممكنة في القاعدة 1.</li>
    <li>C2 = لا ⇐ رفض: {merged[2]} أعمدة في القاعدة 2. و C3 = لا ⇐ رفض مع عرض أقصى مبلغ: {merged[3]} عمودان في القاعدة 3.</li>
    <li>C4 = لا ⇐ مراجعة: {merged[4]} عمودان في القاعدة 4. وبقيت القاعدتان 5 و6 عمودًا واحدًا لكل منهما.</li>
  </ul>
  <p>فصار الجدول <b>6 قواعد بدل 32 حالة</b>، وكل حالة ممكنة تقع تحت قاعدة واحدة فقط (الجدول كامل وغير متعارض)، وهذا
  متحقق منه آليًا في اختبارات المنصة.</p>
  {simplified_table_html()}
  <table><caption>جدول (7): القواعد بصيغة IF … THEN وسبب كل قاعدة</caption>
    <tr><th class="c">القاعدة</th><th class="c">IF</th><th>THEN</th><th>السبب</th></tr>{reasons}
  </table>
  <h2>5.4 شجرة القرار</h2>
  <p>الشروط في الشجرة بترتيب الجدول نفسه: الشروط الإقصائية أولًا (الراتب ثم مدة العمل ثم الحد النظامي)، ثم شروط المراجعة.
  كل فرع «لا» ينتهي بقاعدة، وفرع «نعم» ينتقل للشرط التالي، فكل ورقة في الشجرة قاعدة من الجدول المختصر والنموذجان متكافئان.</p>
  <figure class="keep">{TREE[0]}<figcaption>شكل (1): شجرة القرار</figcaption></figure>
  <h2>5.5 تطبيق النموذج على طلبات افتراضية</h2>
  <table><caption>جدول (8): قرارات النموذج على {len(M["samples"])} طلبات افتراضية (البيانات التجريبية في المنصة)</caption>
    <tr><th>#</th><th>القطاع</th><th>الراتب</th><th>الالتزامات</th><th>مدة العمل</th><th>المبلغ / المدة</th><th>القسط</th>
    <th>الاستقطاع</th><th>القاعدة</th><th>القرار</th></tr>
    {sample_rows()}
  </table>
  <p>النتيجة: <b>{count("approved")}</b> مقبولة مبدئيًا، و<b>{count("review")}</b> تحت المراجعة، و<b>{count("rejected")}</b>
  مرفوضة، وكل قاعدة من القواعد الست انطبقت على طلب واحد على الأقل، ومنها متقاعدان (حد 25%).</p>
</section>"""


def digital() -> str:
    return f"""
<section class="chapter">
  <h1>6. النموذج الرقمي وشرح القرار (XAI)</h1>
  <h2>6.1 المنصة</h2>
  <p>بُنيت منصة ويب عربية بالكامل (من اليمين لليسار) باسم «وافي» وشعار «قرار تمويل واضح وسببه معه»، تعمل على الحاسب
  والجوال، وفيها دوران: <b>المتقدم</b> و<b>محلل الائتمان</b>:</p>
  <p style="text-align:center">{link_btn()}</p>
  <table><caption>جدول (9): صفحات المنصة</caption>
    <tr><th>الصفحة</th><th>لمن</th><th>المحتوى</th></tr>
    <tr><td>الرئيسية</td><td>الجميع</td><td>تعريف بالمنصة، والشروط الخمسة، والحسابات التجريبية</td></tr>
    <tr><td>احسب أهليتي</td><td>الجميع (بلا تسجيل)</td><td>إدخال البيانات والقرار الفوري، وزر «لماذا هذا القرار؟»، وإرسال الطلب بعد تسجيل الدخول</td></tr>
    <tr><td>النموذج المنطقي</td><td>الجميع</td><td>الشروط والإجراءات وطريقة الحساب، وجدول القرار المختصر والكامل، والشجرة، والإنجليزية المهيكلة</td></tr>
    <tr><td>طلباتي</td><td>المتقدم</td><td>الطلبات المرسلة، وقرارها الآلي، وقرار المحلل وملاحظته</td></tr>
    <tr><td>الطلبات</td><td>المحلل</td><td>مؤشرات (الإجمالي، المقبول، تحت المراجعة، المرفوض)، وجدول الطلبات مع التصفية والبحث</td></tr>
    <tr><td>تفاصيل الطلب</td><td>المحلل</td><td>فحص الشروط واحدًا واحدًا، والشرح، وأزرار «اعتماد» و«طلب مستندات» و«رفض» مع ملاحظة، وسجل القرارات</td></tr>
    <tr><td>قواعد القرار</td><td>المحلل</td><td>تعديل الحدود؛ كل حفظ إصدار جديد، والطلبات السابقة تبقى بقواعد إصدارها</td></tr>
    <tr><td>سجل التدقيق</td><td>المحلل</td><td>من غيّر ماذا ومتى: الطلبات والقرارات اليدوية وتعديل القواعد</td></tr>
  </table>
  <h2>6.2 كيف تحقق المنصة المتطلبات</h2>
  <table>
    <tr><th style="width:24%">المتطلب</th><th>ما تقدمه المنصة</th></tr>
    <tr><td>إدخال البيانات</td><td>نموذج بستة حقول مع تحقق فوري من القيم (لا قيم سالبة، المبلغ 1,000 ريال على الأقل، المدة 6–60 شهرًا)، ويقبل الأرقام العربية والإنجليزية. ويُعاد التحقق والحساب في الخادم عند الإرسال.</td></tr>
    <tr><td>القرار الفوري</td><td>بطاقة تتحدث مع كل رقم: الحالة (أيقونة وكلمة ولون)، ورقم القاعدة، ورسالة بسبب واحد مثل «نسبة التزاماتك 47.78% من راتبك، والحد 33.33%»، والقسط، والنسبة، وأقصى قسط وأقصى مبلغ ممكنين.</td></tr>
    <tr><td>التجربة التفاعلية</td><td>تغيير أي قيمة يغيّر القرار فورًا، ويستطيع المحلل تغيير الحدود ورؤية أثرها على الطلبات الجديدة.</td></tr>
    <tr><td>شرح القرار عند الطلب (XAI)</td><td>زر «لماذا هذا القرار؟» للمتقدم، ولوحة الشرح نفسها في صفحة تفاصيل الطلب للمحلل (القسم 6.3).</td></tr>
  </table>
  {fig("w-apply.png", "شكل (2): صفحة «احسب أهليتي»: البيانات والقرار الفوري (الطلب مرفوض بالقاعدة 3 مع أقصى مبلغ ممكن)", "92%")}
  <h2>6.3 شرح القرار (XAI)</h2>
  <p>الشرح لا يُكتب يدويًا ولا يُولَّد بنموذج لغوي، بل يُبنى من الشروط والقواعد نفسها التي اتُّخذ بها القرار، فهو مطابق
  دائمًا لما قرره النظام. ويتكون من أربعة أجزاء:</p>
  <ol>
    <li><b>فحص الشروط بالترتيب:</b> لكل شرط رقمه وسؤاله والقيمتان المقارنتان (مثل «47.78% مقابل 33.33%»)، ونتيجته:
    نجح، أو فشل، أو تحذير (شروط المراجعة)، أو «لم يُفحص» لأن شرطًا قبله حسم القرار (شكل 3).</li>
    <li><b>القاعدة التي انطبقت:</b> رقمها وسببها وصيغتها IF … THEN، مع تظليل عمودها في جدول القرار (شكل 4).</li>
    <li><b>مسار القرار في الشجرة:</b> الفروع التي مر بها الطلب مظللة حتى الورقة التي انتهى إليها (شكل 5).</li>
    <li><b>ما الذي يغيّر القرار؟</b> تفسير مضاد للواقع (Counterfactual) بأرقام محسوبة من القواعد نفسها، مثل المبلغ الذي
    يصبح به الطلب ضمن الحد، والمبلغ الذي يُقبل به مباشرة، أو عدد الأشهر الباقية لاكتمال مدة العمل (شكل 6).</li>
  </ol>
  {fig("w-why-checks.png", "شكل (3): الجزء الأول من الشرح: فحص الشروط بالترتيب وأرقامها", "70%")}
  {fig("w-why-rule.png", "شكل (4): الجزء الثاني: القاعدة 3 بصيغة IF … THEN ومظللة في جدول القرار", "70%")}
  {fig("w-why-tree.png", "شكل (5): الجزء الثالث: مسار القرار في الشجرة", "62%")}
  {fig("w-why-whatif.png", "شكل (6): الجزء الرابع: ما الذي يغيّر القرار", "70%")}
  <h2>6.4 جهة المحلل: المراجعة البشرية والتدقيق</h2>
  <p>القرار الآلي لا يُلغى ولا يُعدَّل، بل يتخذ المحلل قرارًا يدويًا منفصلًا يُحفظ معه اسمه ووقته وملاحظته (والملاحظة إلزامية
  عند الرفض أو طلب المستندات). ويُحفظ مع كل طلب رقم إصدار القواعد ونسخة منها، فيبقى القرار قابلًا للشرح حتى لو تغيّرت
  الحدود لاحقًا، وكل تعديل على القواعد يُسجَّل في سجل التدقيق بالقيمة السابقة والجديدة.</p>
  {fig("w-officer.png", "شكل (7): لوحة المحلل: المؤشرات وجدول الطلبات مع التصفية والبحث", "92%")}
  {fig("w-detail.png", "شكل (8): تفاصيل الطلب للمحلل: البيانات، والقرار الآلي (القاعدة 4)، والشرح، وقرار المحلل اليدوي", "92%")}
  {fig("w-audit.png", "شكل (9): سجل التدقيق: من غيّر ماذا ومتى", "92%")}
  <h2>6.5 أدوات البناء</h2>
  <ul>
    <li><b>Claude Code:</b> أداة برمجة من أدوات الذكاء الاصطناعي التوليدي المقترحة في متطلبات دراسة الحالة، استُخدمت في كتابة
    كود المنصة واختباراته فقط. المنصة نفسها لا تحتوي أي ذكاء اصطناعي: القرار والشرح من القواعد.</li>
    <li><b>Next.js و TypeScript و Tailwind CSS:</b> إطار المنصة ولغتها وتنسيقها. <b>Prisma:</b> قاعدة البيانات (الطلبات،
    والقرارات، وإصدارات القواعد، وسجل التدقيق). <b>Zod:</b> التحقق من المدخلات في المتصفح والخادم.</li>
    <li><b>Vitest:</b> اختبارات آلية لكل قاعدة وللحدود الدقيقة (مثل 33.33% بالضبط)، وللمتقاعدين، والقسمة على صفر، والقيم
    السالبة، ولتطابق الشجرة مع الجدول في الحالات الـ 32. <b>GitHub و Railway:</b> حفظ الكود ونشر المنصة مع قاعدة بيانات PostgreSQL.</li>
  </ul>
</section>"""


def critical() -> str:
    return """
<section class="chapter">
  <h1>7. التفكير الناقد</h1>
  <h2>7.1 مدى دقة النظام</h2>
  <p>النظام <b>دقيق في تطبيق قواعده</b>: نفس المدخلات تعطي نفس القرار دائمًا، والاختبارات الآلية تتحقق من كل قاعدة ومن الحدود
  الدقيقة (نسبة 33.33% بالضبط ضمن الحد وما فوقها لا؛ الراتب 3,000 بالضبط مقبول؛ 12 شهرًا بالضبط لا تحتاج مراجعة)، ومن أن
  كل حالة ممكنة تقع تحت قاعدة واحدة وأن الشجرة تصل لنفس قاعدة الجدول. وتُقارن النسب بأربع خانات عشرية لتجنب أخطاء الكسور
  العشرية في الحاسب، ويعيد الخادم الحساب عند الإرسال فلا يُعتمد على نتيجة المتصفح.</p>
  <p>لكن دقة <b>القرار نفسه</b> محدودة بصحة البيانات والحدود: النظام يأخذ الراتب والالتزامات كما يكتبها العميل، ويحسب القسط
  بهامش ربح ثابت مبسط، بينما تحسب الجهات معدل النسبة السنوي (APR) وقد يختلف القسط الفعلي قليلًا.</p>
  <h2>7.2 نقاط القوة</h2>
  <ul>
    <li>التزام آلي بحدود البنك المركزي السعودي لنسبة الاستقطاع ومدة التمويل.</li>
    <li>شفافية: كل قرار يُشرح بالأرقام والقاعدة ومسار الشجرة، ويعرف العميل بالضبط ما يغيّر القرار.</li>
    <li>العميل يعرف أهليته قبل التقديم وبلا تسجيل، ويُعرض على المرفوض بسبب القسط أقصى مبلغ ممكن بدل الرفض المجرد.</li>
    <li>مراجعة بشرية للحالات الحدية بدل القبول أو الرفض الآلي، مع قرار يدوي موثق ومنفصل عن الآلي.</li>
    <li>قابلية التدقيق: إصدارات للقواعد، ونسخة منها مع كل طلب، وسجل يبين من غيّر ماذا ومتى.</li>
    <li>لا يستخدم أي صفة شخصية (الجنس، الجنسية، العمر، المنطقة)، بل معايير مالية ووظيفية فقط.</li>
  </ul>
  <h2>7.3 نقاط الضعف</h2>
  <ul>
    <li>لا يتحقق من السجل الائتماني (مثل وجود تعثر قائم)، وهو عامل مهم في الواقع أُخرج من النموذج لتبسيطه.</li>
    <li>لا يتحقق من صحة المدخلات؛ القرار صحيح بقدر صحة ما يكتبه العميل، ولا يربط بمصادر رسمية للراتب.</li>
    <li>الحدود حادة: راتب 2,999 ريال يُرفض و3,000 يُقبل، وهامش المراجعة (3 نقاط) اختيار تقديري لا مبني على بيانات.</li>
    <li>لا يغطي أصحاب الأعمال الحرة ومن لهم دخل إضافي، ولا يضم التمويل العقاري الذي ترفع له التعليمات حد الاستقطاع.</li>
  </ul>
  <h2>7.4 احتمالية وجود أخطاء أو تحيز في القرار</h2>
  <ul>
    <li><b>تحيز ضد حديثي التوظيف وموظفي القطاع الخاص:</b> الحد الأدنى لمدة العمل في الخاص (6 أشهر) ضعف الحكومي (3 أشهر)،
    ومن عمل أقل من سنة يُحوَّل للمراجعة دائمًا، وقد يكون قادرًا على السداد. خُفف الأثر بأن الحالة «مراجعة» لا «رفض».</li>
    <li><b>المتقاعدون:</b> حدهم 25%، وهذا من التعليمات وليس تحيزًا من النموذج، لكنه يقلل المبالغ المتاحة لهم.</li>
    <li><b>تحيز المحلل:</b> القرار اليدوي قد يتأثر بتقدير شخصي؛ عولج بإلزام الملاحظة عند الرفض أو طلب المستندات وتسجيل كل قرار.</li>
    <li><b>أخطاء الإدخال وتعديل القواعد:</b> رقم خاطئ يغيّر القرار، وتعديل خاطئ للحدود يؤثر في كل الطلبات الجديدة؛ عولج بالتحقق
    من القيم وحدود منطقية للإعدادات، وإصدارات القواعد، وسجل التدقيق.</li>
  </ul>
  <h2>7.5 مقترحات التحسين</h2>
  <ul>
    <li>إضافة شرط السجل الائتماني (تقرير الجهة الائتمانية) شرطًا إقصائيًا قبل C1.</li>
    <li>ربط المنصة بمصادر التحقق من الراتب ومدة العمل بدل إدخال العميل، ورفع المستندات من داخل المنصة.</li>
    <li>حساب القسط بمعدل النسبة السنوي (APR) كما تفعل الجهات، وإضافة التمويل العقاري والدخل الإضافي.</li>
    <li>مراجعة الحدود (هامش المراجعة، مدة العمل) بعد التشغيل التجريبي بناءً على نسب التعثر الفعلية، وقياس الفرق بين القرار
    الآلي وقرار المحلل لمعرفة القواعد التي تحتاج تعديلًا.</li>
    <li>إشعار المتقدم بالبريد أو الرسائل عند صدور قرار المحلل.</li>
  </ul>
</section>"""


def references() -> str:
    refs = [
        "Barredo Arrieta, A., Díaz-Rodríguez, N., Del Ser, J., Bennetot, A., Tabik, S., Barbado, A., ... Herrera, F. (2020). "
        "Explainable Artificial Intelligence (XAI): Concepts, taxonomies, opportunities and challenges toward responsible AI. "
        "<i>Information Fusion, 58</i>, 82–115. https://doi.org/10.1016/j.inffus.2019.12.012",
        "Dennis, A., Wixom, B. H., &amp; Roth, R. M. (2019). <i>Systems analysis and design</i> (7th ed.). Wiley.",
        "Thomas, L. C., Crook, J., &amp; Edelman, D. (2017). <i>Credit scoring and its applications</i> (2nd ed.). SIAM.",
        "Valacich, J. S., &amp; George, J. F. (2020). <i>Modern systems analysis and design</i> (9th ed.). Pearson.",
        "Wachter, S., Mittelstadt, B., &amp; Russell, C. (2018). Counterfactual explanations without opening the black box: "
        "Automated decisions and the GDPR. <i>Harvard Journal of Law &amp; Technology, 31</i>(2), 841–887.",
        "Vercel. (2026). <i>Next.js documentation</i>. https://nextjs.org/docs",
        "Anthropic. (2026). <i>Claude Code</i> [Software development tool]. https://www.anthropic.com/claude-code",
    ]
    ar = [
        "البنك المركزي السعودي. (د.ت.). <i>مبادئ الإقراض المسؤول لعملاء الأفراد</i> (المواد 15–18). "
        "https://www.rulebook.sama.gov.sa/node/1971",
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
    <tr><td>رابط المنصة الإلكترونية</td><td>{link_btn()}</td></tr>
    <tr><td>الحسابات التجريبية</td><td>محلل: <span class="ltr">officer@wafi.demo</span> · متقدم: <span class="ltr">applicant@wafi.demo</span>
      · كلمة المرور: <span class="ltr">Wafi@1234</span></td></tr>
    <tr><td>الكود المصدري للمنصة (GitHub)</td><td><a href="{REPO_URL}">{REPO_URL}</a></td></tr>
  </table>
</section>"""


def page(body: str) -> str:
    css = (HERE / "fonts.css").read_text(encoding="utf-8") + (HERE / "report.css").read_text(encoding="utf-8")
    return (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            f"<title>دراسة حالة MIS364 - وافي</title><style>{css}</style></head><body>{body}</body></html>")


def report_body() -> str:
    return "".join([cover(), contents(), problem(), evidence(), outcomes(), alternatives(), logical_model(),
                    digital(), critical(), references(), links()])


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
