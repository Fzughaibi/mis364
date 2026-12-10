import type { ApplicationInput, EngineResult } from "@/lib/decision-engine";
import { ACTIONS, CONDITIONS, RULES, whatIf } from "@/lib/decision-model";
import type { DecisionRules } from "@/lib/rules";
import { ChecksList } from "./ChecksList";
import { DecisionTable } from "./DecisionTable";
import { DecisionTree } from "./DecisionTree";

/** XAI: why this decision, built only from the conditions and rules. */
export function Explanation({ input, result, rules }: { input: ApplicationInput; result: EngineResult; rules: DecisionRules }) {
  const rule = RULES[result.rule - 1];
  const ifThen = rule.pattern
    .map((p, i) => (p === "-" ? null : `${CONDITIONS[i].id} = ${p}`))
    .filter(Boolean)
    .join(" AND ");
  return (
    <div className="space-y-6">
      <section>
        <h3 className="mb-2 text-lg font-bold text-pine">١) فحص الشروط بالترتيب</h3>
        <ChecksList checks={result.checks} />
      </section>
      <section>
        <h3 className="mb-2 text-lg font-bold text-pine">٢) القاعدة التي انطبقت: رقم {result.rule.toLocaleString("ar-SA")}</h3>
        <p className="mb-2">{rule.reason}</p>
        <code dir="ltr" className="mb-3 block rounded-lg bg-pine px-3 py-2 text-left text-sm text-sand">
          IF {ifThen} THEN {rule.actions.join(" + ")}
        </code>
        <p className="mb-3 text-sm text-muted">{rule.actions.map((a) => `${a} = ${ACTIONS.find((x) => x.id === a)!.label}`).join("، ")}</p>
        <DecisionTable active={result.rule} />
      </section>
      <section>
        <h3 className="mb-2 text-lg font-bold text-pine">٣) مسار القرار في الشجرة</h3>
        <DecisionTree active={result.rule} />
      </section>
      <section>
        <h3 className="mb-2 text-lg font-bold text-pine">٤) ما الذي يغيّر القرار؟</h3>
        <ul className="list-disc space-y-1 pr-5">
          {whatIf(input, result, rules).map((l) => <li key={l}>{l}</li>)}
        </ul>
      </section>
    </div>
  );
}
