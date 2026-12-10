import { ACTIONS, CONDITIONS, fullTable, RULES } from "@/lib/decision-model";

const YN = { Y: "نعم", N: "لا", "-": "—" } as const;
const cell = "border border-line px-2 py-1.5 text-center";

/** The simplified decision table (course Ch7 layout); the fired rule's column is highlighted. */
export function DecisionTable({ active }: { active?: number }) {
  const on = (n: number) => (n === active ? "bg-[#f6e7c4] font-bold" : "");
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-white">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="bg-sand">
            <th className="border border-line px-3 py-2 text-right">القواعد</th>
            {RULES.map((r) => <th key={r.number} className={`${cell} ${on(r.number)}`}>{r.number.toLocaleString("ar-SA")}</th>)}
          </tr>
        </thead>
        <tbody>
          <tr><td colSpan={RULES.length + 1} className="bg-sand-2 px-3 py-1.5 font-semibold text-pine">الشروط</td></tr>
          {CONDITIONS.map((c, i) => (
            <tr key={c.id}>
              <td className="border border-line px-3 py-1.5"><b>{c.id}</b> {c.question}</td>
              {RULES.map((r) => <td key={r.number} className={`${cell} ${on(r.number)}`}>{YN[r.pattern[i]]}</td>)}
            </tr>
          ))}
          <tr><td colSpan={RULES.length + 1} className="bg-sand-2 px-3 py-1.5 font-semibold text-pine">الإجراءات</td></tr>
          {ACTIONS.map((a) => (
            <tr key={a.id}>
              <td className="border border-line px-3 py-1.5"><b>{a.id}</b> {a.label}</td>
              {RULES.map((r) => <td key={r.number} className={`${cell} ${on(r.number)}`}>{r.actions.includes(a.id) ? "✕" : ""}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The full table: 2^5 = 32 combinations, impossible ones marked, and the rule each merges into. */
export function FullDecisionTable() {
  const cols = fullTable();
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-white">
      <table className="w-full border-collapse text-xs">
        <thead>
          <tr className="bg-sand">
            <th className="border border-line px-2 py-1.5 text-right">الحالة</th>
            {cols.map((c) => <th key={c.number} className="border border-line px-1 py-1.5">{c.number.toLocaleString("ar-SA")}</th>)}
          </tr>
        </thead>
        <tbody>
          {CONDITIONS.map((c) => (
            <tr key={c.id}>
              <td className="border border-line px-2 py-1 font-bold">{c.id}</td>
              {cols.map((col) => <td key={col.number} className={`border border-line px-1 py-1 text-center ${col.impossible ? "bg-sand-2 text-muted" : ""}`}>{col.values[c.id] ? "ن" : "ل"}</td>)}
            </tr>
          ))}
          <tr className="bg-sand-2 font-semibold">
            <td className="border border-line px-2 py-1">القاعدة</td>
            {cols.map((col) => <td key={col.number} className="border border-line px-1 py-1 text-center">{col.impossible ? "✗" : col.rule.number.toLocaleString("ar-SA")}</td>)}
          </tr>
        </tbody>
      </table>
    </div>
  );
}
