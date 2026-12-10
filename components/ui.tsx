// Small shared UI pieces (inputs, buttons, cards) so pages stay consistent.
export const btnPrimary =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-pine px-5 font-semibold text-sand hover:bg-pine-2 disabled:opacity-60";
export const btnGhost =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border border-line bg-white px-5 font-semibold text-pine hover:bg-sand-2";
export const inputCls =
  "num block min-h-11 w-full rounded-lg border border-line bg-white px-3 text-base text-ink placeholder:text-muted/70 focus:border-pine aria-[invalid=true]:border-bad";

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`rounded-2xl border border-line bg-white p-5 shadow-[0_1px_0_#0000000a] ${className}`}>{children}</div>;
}

export function Field({ label, name, hint, error, children }: {
  label: string; name: string; hint?: string; error?: string; children: React.ReactNode;
}) {
  return (
    <div>
      <label htmlFor={name} className="mb-1 block text-sm font-semibold">{label}</label>
      {children}
      {hint && !error && <p id={`${name}-hint`} className="mt-1 text-xs text-muted">{hint}</p>}
      {error && <p id={`${name}-error`} role="alert" className="mt-1 text-sm text-bad">✕ {error}</p>}
    </div>
  );
}

export function Alert({ tone, children }: { tone: "ok" | "bad" | "info"; children: React.ReactNode }) {
  const cls = { ok: "border-ok/30 bg-ok-soft text-ok", bad: "border-bad/30 bg-bad-soft text-bad", info: "border-info/30 bg-info-soft text-info" }[tone];
  const icon = { ok: "✓", bad: "✕", info: "ℹ" }[tone];
  return <p role={tone === "bad" ? "alert" : "status"} className={`rounded-lg border px-4 py-3 text-sm font-medium ${cls}`}><span aria-hidden="true">{icon} </span>{children}</p>;
}
