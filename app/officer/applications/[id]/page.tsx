import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Explanation } from "@/components/Explanation";
import { DecisionForm } from "@/components/forms/DecisionForm";
import { ResultCard } from "@/components/ResultCard";
import { StatusBadge, type BadgeStatus } from "@/components/StatusBadge";
import { Card } from "@/components/ui";
import { prisma } from "@/lib/db";
import { decide, type ApplicationInput, type Check, type Sector } from "@/lib/decision-engine";
import { formatDate, formatMonths, formatNumber, formatSar } from "@/lib/format";
import { DEFAULT_RULES, type DecisionRules } from "@/lib/rules";

export const metadata: Metadata = { title: "تفاصيل الطلب | وافي" };
const SECTOR: Record<string, string> = { gov: "حكومي", private: "خاص", retired: "متقاعد" };

export default async function ApplicationDetail({ params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  if (!Number.isInteger(id)) notFound();
  const app = await prisma.application.findUnique({
    where: { id },
    include: { applicant: true, decisions: { orderBy: { createdAt: "asc" }, include: { decidedBy: true } } },
  });
  if (!app) notFound();

  // Explain with the rules that were active when the application was submitted.
  const rules: DecisionRules = { ...DEFAULT_RULES, ...JSON.parse(app.rulesSnapshot), version: app.rulesVersion };
  const input: ApplicationInput = {
    income: app.income, obligations: app.obligations, serviceMonths: app.serviceMonths,
    sector: app.sector as Sector, amount: app.amount, termMonths: app.termMonths,
  };
  const result = { ...decide(input, rules), checks: JSON.parse(app.checksJson) as Check[] };

  const facts = [
    ["المتقدم", `${app.applicant.name}`],
    ["جهة العمل", SECTOR[app.sector]],
    ["الراتب", formatSar(app.income)],
    ["الالتزامات الحالية", formatSar(app.obligations)],
    ["مدة العمل", formatMonths(app.serviceMonths)],
    ["المبلغ المطلوب", formatSar(app.amount)],
    ["مدة السداد", formatMonths(app.termMonths)],
    ["تاريخ الطلب", formatDate(app.createdAt)],
    ["إصدار القواعد", formatNumber(app.rulesVersion)],
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link href="/officer" className="text-sm font-semibold text-pine underline">→ كل الطلبات</Link>
          <h1 className="text-2xl font-bold text-pine">طلب رقم {formatNumber(app.id)}</h1>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <span className="text-muted">قرار المحلل:</span>
          {app.finalStatus ? <StatusBadge status={app.finalStatus as BadgeStatus} large /> : <span className="text-muted">لم يُراجع بعد</span>}
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
        <div className="space-y-6">
          <Card>
            <h2 className="mb-3 font-bold text-pine">بيانات الطلب</h2>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              {facts.map(([k, v]) => (
                <div key={k}><dt className="text-muted">{k}</dt><dd className="num font-semibold">{v}</dd></div>
              ))}
            </dl>
          </Card>
          <div>
            <h2 className="mb-2 font-bold text-pine">القرار الآلي</h2>
            <ResultCard result={result} />
          </div>
          <Card>
            <h2 className="mb-3 font-bold text-pine">القرار اليدوي</h2>
            <p className="mb-3 text-sm text-muted">يُحفظ منفصلًا عن القرار الآلي ولا يغيّره، ويُسجّل في سجل التدقيق.</p>
            <DecisionForm applicationId={app.id} />
          </Card>
          <Card>
            <h2 className="mb-3 font-bold text-pine">سجل القرارات</h2>
            <ol className="space-y-3 text-sm">
              {app.decisions.map((d) => (
                <li key={d.id} className="border-r-2 border-line pr-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold">{d.kind === "auto" ? "آلي (المحرك)" : `يدوي: ${d.decidedBy?.name ?? "محلل"}`}</span>
                    <StatusBadge status={d.outcome as BadgeStatus} />
                    <span className="text-xs text-muted">{formatDate(d.createdAt)}</span>
                  </div>
                  {d.note && <p className="mt-1 text-muted">{d.note}</p>}
                </li>
              ))}
            </ol>
          </Card>
        </div>
        <Card>
          <h2 className="mb-4 text-lg font-bold text-pine">لماذا هذا القرار؟</h2>
          <Explanation input={input} result={result} rules={rules} />
        </Card>
      </div>
    </div>
  );
}
