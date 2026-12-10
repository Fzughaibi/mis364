import type { EngineResult } from "@/lib/decision-engine";
import { formatPercent, formatSar } from "@/lib/format";
import { StatusBadge } from "./StatusBadge";

const BORDER = { approved: "border-t-ok", review: "border-t-warn", rejected: "border-t-bad" } as const;

export function ResultCard({ result }: { result: EngineResult }) {
  const stats = [
    { label: "القسط الشهري", value: formatSar(result.installment) },
    { label: `نسبة الاستقطاع (الحد ${formatPercent(result.limit)})`, value: result.dbr === null ? "—" : formatPercent(result.dbr) },
    { label: "أقصى قسط ممكن", value: formatSar(result.maxInstallment) },
    { label: "أقصى مبلغ ممكن", value: formatSar(result.maxAmount) },
  ];
  return (
    <section aria-live="polite" className={`rounded-2xl border border-line border-t-8 bg-white p-5 shadow-sm ${BORDER[result.status]}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <StatusBadge status={result.status} large />
        <span className="rounded-full bg-pine px-3 py-1 text-xs font-semibold text-sand">القاعدة {result.rule.toLocaleString("ar-SA")}</span>
      </div>
      <p className="mt-3 text-base">{result.message}</p>
      <dl className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="rounded-xl bg-sand px-3 py-2">
            <dt className="text-xs text-muted">{s.label}</dt>
            <dd className="num text-lg font-bold">{s.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
