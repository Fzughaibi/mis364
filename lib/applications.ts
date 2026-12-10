// Shared helpers for turning an engine result into database fields (used by the app and the seed).
import type { ApplicationInput, EngineResult } from "./decision-engine";
import type { DecisionRules } from "./rules";

export function applicationData(input: ApplicationInput, r: EngineResult, rules: DecisionRules) {
  const { version, ...snapshot } = rules;
  return {
    ...input,
    autoStatus: r.status,
    reasonCode: r.reasonCode,
    ruleNumber: r.rule,
    message: r.message,
    dbr: r.dbr,
    installment: r.installment,
    maxInstallment: r.maxInstallment,
    maxAmount: r.maxAmount,
    checksJson: JSON.stringify(r.checks),
    rulesVersion: version,
    rulesSnapshot: JSON.stringify(snapshot),
  };
}
