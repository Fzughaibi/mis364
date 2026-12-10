import type { Metadata } from "next";
import Link from "next/link";
import { StatusBadge, type BadgeStatus } from "@/components/StatusBadge";
import { Card, btnPrimary, inputCls } from "@/components/ui";
import { prisma } from "@/lib/db";
import { formatDate, formatNumber, formatPercent, formatSar } from "@/lib/format";

export const metadata: Metadata = { title: "لوحة المحلل | وافي" };

const SECTOR = { gov: "حكومي", private: "خاص", retired: "متقاعد" } as Record<string, string>;
const FILTERS = [
  { value: "", label: "الكل" },
  { value: "approved", label: "مقبول" },
  { value: "review", label: "تحت المراجعة" },
  { value: "rejected", label: "مرفوض" },
  { value: "pending", label: "بانتظار المحلل" },
];

export default async function OfficerHome({ searchParams }: { searchParams: Promise<{ status?: string; q?: string }> }) {
  const { status = "", q = "" } = await searchParams;
  const all = await prisma.application.findMany({ orderBy: { createdAt: "desc" }, include: { applicant: { select: { name: true, email: true } } } });
  const kpi = (s: string) => all.filter((a) => a.autoStatus === s).length;
  const term = q.trim().toLowerCase();
  const rows = all.filter((a) => {
    if (status === "pending" ? a.finalStatus !== null : status && a.autoStatus !== status) return false;
    if (!term) return true;
    return String(a.id) === term.replace(/^#/, "") || a.applicant.name.toLowerCase().includes(term) || a.applicant.email.includes(term);
  });
  const cards = [
    { label: "إجمالي الطلبات", value: all.length, cls: "text-pine" },
    { label: "مقبول آليًا", value: kpi("approved"), cls: "text-ok", icon: "✓" },
    { label: "تحت المراجعة", value: kpi("review"), cls: "text-warn", icon: "⏳" },
    { label: "مرفوض آليًا", value: kpi("rejected"), cls: "text-bad", icon: "✕" },
  ];
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-pine">الطلبات</h1>
      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label="مؤشرات">
        {cards.map((c) => (
          <Card key={c.label} className="p-4">
            <p className="text-sm text-muted">{c.icon && <span aria-hidden="true">{c.icon} </span>}{c.label}</p>
            <p className={`num text-3xl font-bold ${c.cls}`}>{formatNumber(c.value)}</p>
          </Card>
        ))}
      </section>

      <form className="flex flex-wrap items-end gap-3" role="search">
        <div>
          <label htmlFor="status" className="mb-1 block text-sm font-semibold">الحالة الآلية</label>
          <select id="status" name="status" defaultValue={status} className={`${inputCls} w-48`}>
            {FILTERS.map((f) => <option key={f.value} value={f.value}>{f.label}</option>)}
          </select>
        </div>
        <div className="min-w-56 flex-1">
          <label htmlFor="q" className="mb-1 block text-sm font-semibold">بحث</label>
          <input id="q" name="q" defaultValue={q} placeholder="اسم المتقدم أو بريده أو رقم الطلب" className={inputCls} />
        </div>
        <button className={btnPrimary}>تطبيق</button>
        {(status || q) && <Link href="/officer" className="min-h-11 content-center px-2 text-sm font-semibold text-pine underline">مسح</Link>}
      </form>

      <div className="overflow-x-auto rounded-xl border border-line bg-white">
        <table className="w-full min-w-[64rem] border-collapse text-sm">
          <caption className="sr-only">قائمة الطلبات</caption>
          <thead className="bg-sand text-right text-xs text-muted">
            <tr>
              {["#", "المتقدم", "القطاع", "المبلغ", "القسط", "الاستقطاع", "القاعدة", "القرار الآلي", "قرار المحلل", "التاريخ", ""].map((h, i) => (
                <th key={i} scope="col" className="border-b border-line px-3 py-2 font-semibold">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((a) => (
              <tr key={a.id} className="whitespace-nowrap border-b border-line last:border-0 hover:bg-sand/60">
                <td className="num px-3 py-2">{formatNumber(a.id)}</td>
                <td className="whitespace-normal px-3 py-2 font-medium">{a.applicant.name}</td>
                <td className="px-3 py-2">{SECTOR[a.sector]}</td>
                <td className="num px-3 py-2">{formatSar(a.amount)}</td>
                <td className="num px-3 py-2">{formatSar(a.installment)}</td>
                <td className="num px-3 py-2">{a.dbr === null ? "—" : formatPercent(a.dbr)}</td>
                <td className="num px-3 py-2 text-center">{formatNumber(a.ruleNumber)}</td>
                <td className="px-3 py-2"><StatusBadge status={a.autoStatus as BadgeStatus} /></td>
                <td className="px-3 py-2">{a.finalStatus ? <StatusBadge status={a.finalStatus as BadgeStatus} /> : <span className="text-muted">لم يُراجع</span>}</td>
                <td className="px-3 py-2 text-xs text-muted">{formatDate(a.createdAt)}</td>
                <td className="px-3 py-2"><Link href={`/officer/applications/${a.id}`} className="inline-flex min-h-11 items-center font-semibold text-pine underline">التفاصيل</Link></td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td colSpan={11} className="px-3 py-8 text-center text-muted">لا توجد طلبات مطابقة.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
