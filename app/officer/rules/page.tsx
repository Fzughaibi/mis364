import type { Metadata } from "next";
import { RulesForm } from "@/components/forms/RulesForm";
import { Card } from "@/components/ui";
import { formatDate, formatNumber } from "@/lib/format";
import { prisma } from "@/lib/db";
import { getActiveRules } from "@/lib/rules-store";

export const metadata: Metadata = { title: "قواعد القرار | وافي" };

export default async function RulesPage() {
  const [rules, history] = await Promise.all([
    getActiveRules(),
    prisma.decisionRules.findMany({ orderBy: { version: "desc" }, take: 20 }),
  ]);
  const users = await prisma.user.findMany({ where: { id: { in: history.map((h) => h.createdById).filter((x): x is number => x !== null) } } });
  const nameOf = (id: number | null) => users.find((u) => u.id === id)?.name ?? "النظام (البيانات الأولية)";
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-pine">قواعد القرار</h1>
        <p className="max-w-3xl text-muted">
          الحدود التي يقرأها المحرك. كل حفظ ينشئ إصدارًا جديدًا ويُسجَّل في سجل التدقيق، والطلبات السابقة تبقى بقواعد إصدارها
          حتى يبقى قرارها قابلًا للتفسير. حد الاستقطاع ٣٣٫٣٣٪ و٢٥٪ ومدة ٦٠ شهرًا من مبادئ ساما للإقراض المسؤول؛ غيّرها فقط للتجربة.
        </p>
      </header>
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <Card>
          <h2 className="mb-4 font-bold text-pine">الإصدار الحالي: {formatNumber(rules.version)}</h2>
          <RulesForm rules={rules} />
        </Card>
        <Card>
          <h2 className="mb-3 font-bold text-pine">الإصدارات</h2>
          <ol className="space-y-2 text-sm">
            {history.map((h) => (
              <li key={h.id} className="flex flex-wrap justify-between gap-2 border-b border-line pb-2 last:border-0">
                <span className="font-semibold">الإصدار {formatNumber(h.version)}</span>
                <span className="text-muted">{nameOf(h.createdById)} · {formatDate(h.createdAt)}</span>
              </li>
            ))}
          </ol>
        </Card>
      </div>
    </div>
  );
}
