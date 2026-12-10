import type { Check } from "@/lib/decision-engine";

const STYLE = {
  pass: { icon: "✓", word: "نجح", cls: "text-ok bg-ok-soft" },
  fail: { icon: "✕", word: "فشل", cls: "text-bad bg-bad-soft" },
  warn: { icon: "!", word: "تحذير", cls: "text-warn bg-warn-soft" },
  skipped: { icon: "–", word: "لم يُفحص", cls: "text-muted bg-sand-2" },
} as const;

export function ChecksList({ checks }: { checks: Check[] }) {
  return (
    <ol className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-white">
      {checks.map((c) => {
        const s = STYLE[c.status];
        return (
          <li key={c.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
            <span className="w-8 font-bold text-pine">{c.id}</span>
            <span className="min-w-48 flex-1">
              <span className="block font-medium">{c.label}</span>
              <span className="num block text-sm text-muted">{c.detail}</span>
            </span>
            <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-sm font-semibold ${s.cls}`}>
              <span aria-hidden="true">{s.icon}</span>{s.word}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
