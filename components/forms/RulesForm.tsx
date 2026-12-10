"use client";

import { useActionState } from "react";
import { updateRulesAction, type FormState } from "@/app/actions";
import { Alert, btnPrimary, inputCls } from "@/components/ui";
import { RATIO_FIELDS, RULE_LABELS, type DecisionRules } from "@/lib/rules";

const initial: FormState = {};
type Key = keyof typeof RULE_LABELS;

export function RulesForm({ rules }: { rules: DecisionRules }) {
  const [state, action, pending] = useActionState(updateRulesAction, initial);
  const keys = Object.keys(RULE_LABELS) as Key[];
  return (
    <form action={action} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        {keys.map((k) => {
          const ratio = RATIO_FIELDS.has(k);
          const value = ratio ? Math.round(rules[k] * 10_000) / 100 : rules[k];
          return (
            <div key={k}>
              <label htmlFor={k} className="mb-1 block text-sm font-semibold">{RULE_LABELS[k]}</label>
              <div className="relative">
                <input id={k} name={k} type="number" step="any" defaultValue={value} required className={`${inputCls} pl-14`} dir="ltr" />
                <span className="pointer-events-none absolute inset-y-0 left-3 flex items-center text-sm text-muted">{ratio ? "٪" : k.includes("Service") || k.includes("Months") ? "شهر" : "ريال"}</span>
              </div>
            </div>
          );
        })}
      </div>
      {state.error && <Alert tone="bad">{state.error}</Alert>}
      {state.ok && <Alert tone="ok">{state.ok}</Alert>}
      <button className={btnPrimary} disabled={pending}>{pending ? "جارٍ الحفظ…" : "حفظ كإصدار جديد"}</button>
    </form>
  );
}
