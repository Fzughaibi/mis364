import type { Metadata } from "next";
import Link from "next/link";
import { ACTION_LABEL, describeChange } from "@/lib/audit-format";
import { prisma } from "@/lib/db";
import { formatDate, formatNumber } from "@/lib/format";

export const metadata: Metadata = { title: "سجل التدقيق | وافي" };

export default async function AuditPage() {
  const rows = await prisma.auditLog.findMany({ orderBy: { createdAt: "desc" }, take: 200, include: { user: { select: { name: true, role: true } } } });
  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold text-pine">سجل التدقيق</h1>
        <p className="text-muted">من غيّر ماذا ومتى: الطلبات، القرارات اليدوية، وتعديل القواعد (آخر ٢٠٠ حدث).</p>
      </header>
      <div className="overflow-x-auto rounded-xl border border-line bg-white">
        <table className="w-full min-w-[48rem] border-collapse text-sm">
          <caption className="sr-only">سجل التدقيق</caption>
          <thead className="bg-sand text-right text-xs text-muted">
            <tr>{["الوقت", "المستخدم", "الحدث", "العنصر", "التغيير"].map((h) => <th key={h} scope="col" className="border-b border-line px-3 py-2 font-semibold">{h}</th>)}</tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-b border-line align-top last:border-0">
                <td className="whitespace-nowrap px-3 py-2 text-xs text-muted">{formatDate(r.createdAt)}</td>
                <td className="px-3 py-2">{r.user ? `${r.user.name}${r.user.role === "officer" ? " (محلل)" : ""}` : "النظام"}</td>
                <td className="px-3 py-2 font-semibold">{ACTION_LABEL[r.action] ?? r.action}</td>
                <td className="px-3 py-2">
                  {r.entity === "application" && r.entityId ? (
                    <Link className="font-semibold text-pine underline" href={`/officer/applications/${r.entityId}`}>طلب {formatNumber(Number(r.entityId))}</Link>
                  ) : r.entity === "rules" ? `القواعد، إصدار ${formatNumber(Number(r.entityId ?? 0))}` : r.entity === "user" ? "حساب" : r.entity}
                </td>
                <td className="px-3 py-2">
                  <ul className="space-y-0.5">{describeChange(r.before, r.after).map((l) => <li key={l}>{l}</li>)}</ul>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
