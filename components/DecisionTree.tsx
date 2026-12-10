import { ACTIONS, CONDITIONS, RULES, TREE } from "@/lib/decision-model";

const label = (rule: number) => RULES[rule - 1].actions.map((a) => ACTIONS.find((x) => x.id === a)!.label).join(" + ");
const tone = (rule: number) => (rule <= 3 ? "border-bad/40 bg-bad-soft" : rule <= 5 ? "border-warn/40 bg-warn-soft" : "border-ok/40 bg-ok-soft");

/** The decision tree as a chain: each condition's "no" branch ends at a rule; the path of `active` is highlighted. */
export function DecisionTree({ active }: { active?: number }) {
  return (
    <ol className="space-y-2">
      {TREE.map((node, i) => {
        const cond = CONDITIONS.find((c) => c.id === node.cond)!;
        const onPath = active !== undefined && active >= node.noRule;
        const endsHere = active === node.noRule;
        return (
          <li key={node.cond} className="grid grid-cols-[1fr_auto_1fr] items-center gap-2">
            <div className={`rounded-xl border-2 bg-white px-3 py-2 ${onPath ? "border-gold" : "border-line"}`}>
              <span className="font-bold text-pine">{cond.id}</span> {cond.short}
              {i < TREE.length - 1 && <span className="mt-1 block text-xs text-muted">نعم ↓ إلى {TREE[i + 1].cond}</span>}
              {i === TREE.length - 1 && <span className="mt-1 block text-xs text-muted">نعم ← القاعدة ٦</span>}
            </div>
            <span className={`text-sm font-semibold ${endsHere ? "text-gold" : "text-muted"}`}>لا ←</span>
            <div className={`rounded-xl border-2 px-3 py-2 text-sm ${tone(node.noRule)} ${endsHere ? "ring-4 ring-gold/60" : ""}`}>
              <b>القاعدة {node.noRule.toLocaleString("ar-SA")}</b>: {label(node.noRule)}
            </div>
          </li>
        );
      })}
      <li className="grid grid-cols-[1fr_auto_1fr] items-center gap-2">
        <span />
        <span />
        <div className={`rounded-xl border-2 px-3 py-2 text-sm ${tone(6)} ${active === 6 ? "ring-4 ring-gold/60" : ""}`}>
          <b>القاعدة ٦</b>: {label(6)} (كل الشروط نعم)
        </div>
      </li>
    </ol>
  );
}
