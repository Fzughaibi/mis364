import type { Metadata } from "next";
import { DecisionTable, FullDecisionTable } from "@/components/DecisionTable";
import { DecisionTree } from "@/components/DecisionTree";
import { Card } from "@/components/ui";
import { ACTIONS, CONDITIONS, fullTable } from "@/lib/decision-model";
import { formatNumber, formatPercent, formatSar } from "@/lib/format";
import { getActiveRules } from "@/lib/rules-store";

export const metadata: Metadata = { title: "النموذج المنطقي | وافي" };

const PSEUDO = `IF income < MIN_INCOME                       THEN reject            (rule 1)
ELSE IF not retired AND service < MIN_SERVICE  THEN reject            (rule 2)
ELSE IF dbr > LIMIT                            THEN reject + maxAmount (rule 3)
ELSE IF dbr > LIMIT - REVIEW_MARGIN            THEN review            (rule 4)
ELSE IF not retired AND service < 12           THEN review + statement (rule 5)
ELSE                                                approve           (rule 6)`;

export default async function ModelPage() {
  const rules = await getActiveRules();
  const cols = fullTable();
  const impossibleCount = cols.filter((c) => c.impossible).length;
  return (
    <div className="space-y-8">
      <header>
        <h1 className="mb-1 text-2xl font-bold text-pine">النموذج المنطقي للقرار</h1>
        <p className="max-w-3xl text-muted">
          هذا هو المنطق نفسه الذي ينفّذه المحرك في كل طلب: خمسة شروط نعم/لا تُفحص بالترتيب، وخمسة إجراءات، وست قواعد.
          الأرقام أدناه من القواعد الحالية (الإصدار {rules.version.toLocaleString("ar-SA")}).
        </p>
      </header>

      <section className="grid gap-4 md:grid-cols-2">
        <Card>
          <h2 className="mb-3 font-bold text-pine">الشروط</h2>
          <ol className="space-y-2 text-sm">
            {CONDITIONS.map((c) => (
              <li key={c.id} className="flex gap-2"><b dir="ltr" className="w-7 shrink-0">{c.id}</b><span>{c.question}</span></li>
            ))}
          </ol>
        </Card>
        <Card>
          <h2 className="mb-3 font-bold text-pine">الإجراءات</h2>
          <ul className="mb-4 space-y-2 text-sm">
            {ACTIONS.map((a) => <li key={a.id} className="flex gap-2"><b dir="ltr" className="w-7 shrink-0">{a.id}</b><span>{a.label}</span></li>)}
          </ul>
          <h3 className="mb-1 text-sm font-bold">طريقة الحساب</h3>
          <ul className="space-y-1 text-sm text-muted">
            <li>معامل الربح = ١ + {formatPercent(rules.annualRate)} × مدة السداد ÷ ١٢</li>
            <li>القسط = المبلغ × المعامل ÷ مدة السداد</li>
            <li>نسبة الاستقطاع = (الالتزامات + القسط) ÷ الراتب</li>
            <li>أقصى قسط = الحد × الراتب − الالتزامات؛ أقصى مبلغ = أقصى قسط × المدة ÷ المعامل</li>
            <li>الحد: {formatPercent(rules.dbrLimitEmployee)} للموظف و{formatPercent(rules.dbrLimitRetired)} للمتقاعد؛ الحد الأدنى للراتب {formatSar(rules.minIncome)}.</li>
          </ul>
        </Card>
      </section>

      <section>
        <h2 className="mb-2 text-xl font-bold text-pine">جدول القرار المختصر (٦ قواعد)</h2>
        <p className="mb-3 text-sm text-muted">«—» تعني أن الشرط لا يؤثر في هذه القاعدة. كل حالة ممكنة تقع تحت قاعدة واحدة فقط.</p>
        <DecisionTable />
      </section>

      <section>
        <h2 className="mb-2 text-xl font-bold text-pine">شجرة القرار</h2>
        <p className="mb-3 text-sm text-muted">تبدأ من C1. «نعم» تنتقل للشرط التالي، و«لا» تنتهي عند قاعدة.</p>
        <Card><DecisionTree /></Card>
      </section>

      <section>
        <h2 className="mb-2 text-xl font-bold text-pine">جدول القرار الكامل (٢⁵ = {formatNumber(cols.length)} حالة)</h2>
        <p className="mb-3 text-sm text-muted">
          ن = نعم، ل = لا. الصف الأخير رقم القاعدة المختصرة التي تندمج فيها الحالة. {formatNumber(impossibleCount)} حالة مستحيلة (✗ بخلفية رمادية):
          لا تكون النسبة بعيدة عن الحد وهي فوقه (C4 بلا C3)، ومن أكمل ١٢ شهرًا تجاوز الحد الأدنى للقطاع (C5 بلا C2).
        </p>
        <FullDecisionTable />
      </section>

      <section>
        <h2 className="mb-2 text-xl font-bold text-pine">الصياغة المنظمة (Structured English)</h2>
        <pre dir="ltr" className="overflow-x-auto rounded-xl bg-pine p-4 text-left text-sm leading-7 text-sand">{PSEUDO}</pre>
      </section>

      <p className="text-xs text-muted">
        المصدر النظامي لحدود الاستقطاع ومدة السداد: البنك المركزي السعودي، مبادئ الإقراض المسؤول لعملاء الأفراد (المواد ١٥–١٨).
        بقية الحدود افتراضات تعليمية يعدّلها المحلل من صفحة القواعد.
      </p>
    </div>
  );
}
