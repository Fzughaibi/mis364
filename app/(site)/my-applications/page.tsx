import type { Metadata } from "next";
import Link from "next/link";
import { StatusBadge, type BadgeStatus } from "@/components/StatusBadge";
import { Alert, Card, btnPrimary } from "@/components/ui";
import { requireUser } from "@/lib/auth";
import { prisma } from "@/lib/db";
import { formatDate, formatPercent, formatSar } from "@/lib/format";

export const metadata: Metadata = { title: "طلباتي | وافي" };

export default async function MyApplications({ searchParams }: { searchParams: Promise<{ new?: string }> }) {
  const session = await requireUser("/my-applications");
  const { new: newId } = await searchParams;
  const apps = await prisma.application.findMany({
    where: { applicantId: session.userId },
    orderBy: { createdAt: "desc" },
    include: { decisions: { where: { kind: "manual" }, orderBy: { createdAt: "desc" }, take: 1 } },
  });
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-pine">طلباتي</h1>
        <Link href="/apply" className={btnPrimary}>طلب جديد</Link>
      </div>
      {newId && <Alert tone="ok">أُرسل طلبك رقم {Number(newId).toLocaleString("ar-SA")}، وهذا قراره الآلي. سيراجعه محلل الائتمان.</Alert>}
      {apps.length === 0 ? (
        <Card className="py-10 text-center text-muted">لا توجد طلبات بعد. <Link className="font-semibold text-pine underline" href="/apply">احسب أهليتك وأرسل طلبًا</Link>.</Card>
      ) : (
        <ul className="space-y-3">
          {apps.map((a) => {
            const manual = a.decisions[0];
            return (
              <li key={a.id}>
                <Card className={String(a.id) === newId ? "ring-2 ring-gold" : ""}>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="text-sm text-muted">طلب رقم <span className="num">{a.id.toLocaleString("ar-SA")}</span> · {formatDate(a.createdAt)}</p>
                      <p className="text-lg font-bold">{formatSar(a.amount)} على {a.termMonths.toLocaleString("ar-SA")} شهرًا</p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-sm">
                      <span className="text-muted">القرار الآلي:</span>
                      <StatusBadge status={a.autoStatus as BadgeStatus} />
                    </div>
                  </div>
                  <p className="mt-2">{a.message}</p>
                  <p className="mt-1 text-sm text-muted">
                    القسط {formatSar(a.installment)} · نسبة الاستقطاع {a.dbr === null ? "—" : formatPercent(a.dbr)} · القاعدة رقم {a.ruleNumber.toLocaleString("ar-SA")}
                  </p>
                  <div className="mt-3 rounded-lg bg-sand p-3 text-sm">
                    {manual ? (
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold">قرار المحلل:</span>
                        <StatusBadge status={manual.outcome as BadgeStatus} />
                        {manual.note && <span className="text-muted">«{manual.note}»</span>}
                      </div>
                    ) : (
                      <span className="text-muted">⏳ بانتظار مراجعة محلل الائتمان.</span>
                    )}
                  </div>
                </Card>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
