// Status never relies on colour alone: every badge has an icon and a word.
export type BadgeStatus = "approved" | "review" | "rejected" | "documents";

const STYLES: Record<BadgeStatus, { label: string; icon: string; cls: string }> = {
  approved: { label: "مقبول", icon: "✓", cls: "bg-ok-soft text-ok border-ok/30" },
  review: { label: "تحت المراجعة", icon: "⏳", cls: "bg-warn-soft text-warn border-warn/30" },
  rejected: { label: "مرفوض", icon: "✕", cls: "bg-bad-soft text-bad border-bad/30" },
  documents: { label: "مطلوب مستندات", icon: "📄", cls: "bg-info-soft text-info border-info/30" },
};

export const STATUS_LABEL: Record<BadgeStatus, string> = Object.fromEntries(
  Object.entries(STYLES).map(([k, v]) => [k, v.label]),
) as Record<BadgeStatus, string>;

export function StatusBadge({ status, large = false }: { status: BadgeStatus; large?: boolean }) {
  const s = STYLES[status];
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border font-semibold ${s.cls} ${large ? "px-4 py-1.5 text-lg" : "px-2.5 py-0.5 text-sm"}`}>
      <span aria-hidden="true">{s.icon}</span>
      {s.label}
    </span>
  );
}
