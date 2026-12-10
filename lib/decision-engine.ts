// The decision engine: a pure function with no UI or database dependency.
// Rules are evaluated in order and the first rule that applies stops the evaluation.
// The same logic is written as a decision table (lib/decision-model.ts) for the case study.

import { formatMonths, formatPercent, formatSar } from "./format";
import type { DecisionRules } from "./rules";

export type Sector = "gov" | "private" | "retired";
export type Status = "approved" | "review" | "rejected";
export type CheckStatus = "pass" | "fail" | "warn" | "skipped";
export type ReasonCode =
  | "LOW_INCOME"
  | "SHORT_SERVICE"
  | "DBR_EXCEEDED"
  | "DBR_NEAR_LIMIT"
  | "SERVICE_UNDER_12"
  | "OK";

export interface ApplicationInput {
  income: number; // gross monthly salary or pension, SAR
  obligations: number; // current monthly installments, SAR
  serviceMonths: number; // months with the current employer
  sector: Sector;
  amount: number; // requested finance, SAR
  termMonths: number;
}

export interface Check {
  id: "C1" | "C2" | "C3" | "C4" | "C5";
  label: string;
  status: CheckStatus;
  detail: string;
}

export interface Measures {
  factor: number;
  installment: number;
  dbr: number | null; // null when income is 0
  limit: number;
  maxInstallment: number;
  maxAmount: number;
}

export interface EngineResult extends Measures {
  status: Status;
  reasonCode: ReasonCode;
  rule: number; // number of the rule in the decision table (1..6)
  message: string;
  checks: Check[];
  conditions: Record<Check["id"], boolean>;
}

const round2 = (x: number) => Math.round(x * 100) / 100;
/** Ratios are compared at 4 decimals (33.33% exactly equals the 0.3333 limit). */
const round4 = (x: number) => Math.round(x * 10_000) / 10_000;

export function minService(sector: Sector, rules: DecisionRules): number {
  if (sector === "retired") return 0;
  return sector === "gov" ? rules.minServiceGov : rules.minServicePrivate;
}

export function computeMeasures(input: ApplicationInput, rules: DecisionRules): Measures {
  const term = Math.max(input.termMonths, 1);
  const factor = 1 + (rules.annualRate * term) / 12;
  const installment = (input.amount * factor) / term;
  const limit = input.sector === "retired" ? rules.dbrLimitRetired : rules.dbrLimitEmployee;
  const dbr = input.income > 0 ? round4((input.obligations + installment) / input.income) : null;
  const maxInstallment = Math.max(0, limit * input.income - input.obligations);
  return {
    factor,
    installment: round2(installment),
    dbr,
    limit,
    maxInstallment: round2(maxInstallment),
    maxAmount: Math.floor((maxInstallment * term) / factor / 100) * 100,
  };
}

/** The five yes/no conditions of the decision table. */
export function evaluateConditions(input: ApplicationInput, m: Measures, rules: DecisionRules) {
  const retired = input.sector === "retired";
  const dbr = m.dbr ?? Number.POSITIVE_INFINITY;
  return {
    C1: input.income >= rules.minIncome,
    C2: retired || input.serviceMonths >= minService(input.sector, rules),
    C3: dbr <= m.limit,
    C4: dbr <= round4(m.limit - rules.reviewMargin),
    C5: retired || input.serviceMonths >= rules.reviewServiceMonths,
  };
}

/** First-match order: the first failing condition decides. */
const ORDER: { id: Check["id"]; rule: number; status: Status; reason: ReasonCode }[] = [
  { id: "C1", rule: 1, status: "rejected", reason: "LOW_INCOME" },
  { id: "C2", rule: 2, status: "rejected", reason: "SHORT_SERVICE" },
  { id: "C3", rule: 3, status: "rejected", reason: "DBR_EXCEEDED" },
  { id: "C4", rule: 4, status: "review", reason: "DBR_NEAR_LIMIT" },
  { id: "C5", rule: 5, status: "review", reason: "SERVICE_UNDER_12" },
];

function message(code: ReasonCode, input: ApplicationInput, m: Measures, rules: DecisionRules): string {
  const dbr = formatPercent(m.dbr ?? 1);
  switch (code) {
    case "LOW_INCOME":
      return `راتبك ${formatSar(input.income)}، والحد الأدنى ${formatSar(rules.minIncome)}.`;
    case "SHORT_SERVICE":
      return `مدة عملك ${formatMonths(input.serviceMonths)}، والحد الأدنى ${formatMonths(minService(input.sector, rules))}.`;
    case "DBR_EXCEEDED":
      return `نسبة التزاماتك ${dbr} من راتبك، والحد ${formatPercent(m.limit)}. أقصى مبلغ ممكن ${formatSar(m.maxAmount)}.`;
    case "DBR_NEAR_LIMIT":
      return `نسبة التزاماتك ${dbr} من راتبك، وهي قريبة من الحد ${formatPercent(m.limit)}، فيُراجع الطلب.`;
    case "SERVICE_UNDER_12":
      return `مدة عملك ${formatMonths(input.serviceMonths)} أقل من ${formatMonths(rules.reviewServiceMonths)}، فيُطلب كشف حساب ٣ أشهر.`;
    default:
      return `نسبة التزاماتك ${dbr} من راتبك ضمن الحد ${formatPercent(m.limit)}، والطلب مقبول مبدئيًا.`;
  }
}

function buildChecks(input: ApplicationInput, m: Measures, c: Record<Check["id"], boolean>, rules: DecisionRules, failedAt: number): Check[] {
  const retired = input.sector === "retired";
  const dbr = m.dbr === null ? "غير محسوبة (الراتب صفر)" : formatPercent(m.dbr);
  const defs: Omit<Check, "status">[] = [
    { id: "C1", label: "الراتب ≥ الحد الأدنى", detail: `${formatSar(input.income)} مقابل ${formatSar(rules.minIncome)}` },
    { id: "C2", label: "مدة العمل ≥ الحد الأدنى للقطاع", detail: retired ? "متقاعد: لا ينطبق" : `${formatMonths(input.serviceMonths)} مقابل ${formatMonths(minService(input.sector, rules))}` },
    { id: "C3", label: "نسبة الاستقطاع ≤ الحد", detail: `${dbr} مقابل ${formatPercent(m.limit)}` },
    { id: "C4", label: "نسبة الاستقطاع بعيدة عن الحد (خارج هامش المراجعة)", detail: `${dbr} مقابل ${formatPercent(round4(m.limit - rules.reviewMargin))}` },
    { id: "C5", label: "مدة العمل ≥ ١٢ شهرًا", detail: retired ? "متقاعد: لا ينطبق" : `${formatMonths(input.serviceMonths)} مقابل ${formatMonths(rules.reviewServiceMonths)}` },
  ];
  return defs.map((d, i) => {
    if (i > failedAt) return { ...d, status: "skipped" as const };
    if (c[d.id]) return { ...d, status: "pass" as const };
    return { ...d, status: ORDER[i].status === "review" ? ("warn" as const) : ("fail" as const) };
  });
}

export function decide(input: ApplicationInput, rules: DecisionRules): EngineResult {
  const m = computeMeasures(input, rules);
  const conditions = evaluateConditions(input, m, rules);
  const failed = ORDER.findIndex((o) => !conditions[o.id]);
  const hit = failed === -1 ? { rule: 6, status: "approved" as Status, reason: "OK" as ReasonCode } : ORDER[failed];
  return {
    ...m,
    status: hit.status,
    reasonCode: hit.reason,
    rule: hit.rule,
    message: message(hit.reason, input, m, rules),
    checks: buildChecks(input, m, conditions, rules, failed === -1 ? ORDER.length : failed),
    conditions,
  };
}
