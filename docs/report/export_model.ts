// Prints the logical model, defaults and the demo applications with their decisions as JSON,
// so the report uses exactly the platform's code.  Run: npx tsx docs/report/export_model.ts
import { decide } from "../../lib/decision-engine";
import { ACTIONS, CONDITIONS, fullTable, RULES, TREE, whatIf } from "../../lib/decision-model";
import { DEFAULT_RULES } from "../../lib/rules";
import { APPLICANTS, CASES } from "../../prisma/demo-data";

const samples = CASES.map(([who, input], i) => {
  const r = decide(input, DEFAULT_RULES);
  return {
    id: i + 1, name: APPLICANTS[who].name, input,
    status: r.status, rule: r.rule, reasonCode: r.reasonCode, message: r.message,
    dbr: r.dbr, limit: r.limit, installment: r.installment, maxInstallment: r.maxInstallment, maxAmount: r.maxAmount,
    checks: r.checks, whatIf: whatIf(input, r, DEFAULT_RULES),
  };
});
const full = fullTable().map((c) => ({ number: c.number, values: c.values, rule: c.rule.number, impossible: c.impossible }));
process.stdout.write(JSON.stringify({ defaults: DEFAULT_RULES, conditions: CONDITIONS, actions: ACTIONS, rules: RULES, tree: TREE, full, samples }, null, 1));
