// The engine's logic written as the case study's logical model (course Ch7):
// conditions, actions, the simplified decision table, the full table, the decision tree,
// and "what would change the decision" explanations. Pure code, shared by the UI and the report.

import { type ApplicationInput, type Check, type EngineResult, minService } from "./decision-engine";
import { formatMonths, formatSar } from "./format";
import type { DecisionRules } from "./rules";

export type CondId = Check["id"];
export type Entry = "Y" | "N" | "-";

export const CONDITIONS: { id: CondId; question: string; short: string }[] = [
  { id: "C1", question: "هل الراتب ≥ الحد الأدنى (٣٬٠٠٠ ريال)؟", short: "الراتب كافٍ؟" },
  { id: "C2", question: "هل مدة العمل ≥ الحد الأدنى للقطاع (٣ أشهر حكومي، ٦ خاص) أو العميل متقاعد؟", short: "مدة العمل ≥ الحد الأدنى؟" },
  { id: "C3", question: "هل نسبة الاستقطاع ≤ الحد (٣٣٫٣٣٪ للموظف، ٢٥٪ للمتقاعد)؟", short: "الاستقطاع ضمن الحد؟" },
  { id: "C4", question: "هل نسبة الاستقطاع خارج آخر ٣ نقاط قبل الحد؟", short: "بعيد عن الحد؟" },
  { id: "C5", question: "هل مدة العمل ≥ ١٢ شهرًا أو العميل متقاعد؟", short: "مدة العمل ≥ ١٢ شهرًا؟" },
];

export const ACTIONS: { id: string; label: string }[] = [
  { id: "A1", label: "قبول مبدئي" },
  { id: "A2", label: "تحويل للمراجعة" },
  { id: "A3", label: "طلب كشف حساب ٣ أشهر" },
  { id: "A4", label: "رفض الطلب" },
  { id: "A5", label: "عرض أقصى مبلغ ممكن" },
];

export interface TableRule {
  number: number;
  pattern: Entry[]; // C1..C5
  actions: string[];
  reason: string;
}

export const RULES: TableRule[] = [
  { number: 1, pattern: ["N", "-", "-", "-", "-"], actions: ["A4"], reason: "الراتب أقل من الحد الأدنى، وهذا يكفي للرفض." },
  { number: 2, pattern: ["Y", "N", "-", "-", "-"], actions: ["A4"], reason: "مدة العمل أقل من الحد الأدنى للقطاع." },
  { number: 3, pattern: ["Y", "Y", "N", "-", "-"], actions: ["A4", "A5"], reason: "القسط يتجاوز حد الاستقطاع النظامي، ويُعرض على العميل أقصى مبلغ ممكن." },
  { number: 4, pattern: ["Y", "Y", "Y", "N", "-"], actions: ["A2"], reason: "النسبة ضمن الحد لكنها قريبة منه، فيراجعها المحلل." },
  { number: 5, pattern: ["Y", "Y", "Y", "Y", "N"], actions: ["A2", "A3"], reason: "القدرة على السداد جيدة لكن مدة العمل أقل من سنة، فيُطلب كشف حساب." },
  { number: 6, pattern: ["Y", "Y", "Y", "Y", "Y"], actions: ["A1"], reason: "كل الشروط متحققة." },
];

const IDS: CondId[] = ["C1", "C2", "C3", "C4", "C5"];

export function matches(rule: TableRule, values: Record<CondId, boolean>): boolean {
  return rule.pattern.every((p, i) => p === "-" || (p === "Y") === values[IDS[i]]);
}

export function findRule(values: Record<CondId, boolean>): TableRule {
  const hit = RULES.filter((r) => matches(r, values));
  if (hit.length !== 1) throw new Error(`decision table must match exactly one rule, got ${hit.length}`);
  return hit[0];
}

/** Combinations that cannot happen: C4 implies C3, and C5 implies C2 (12 months ≥ any sector minimum). */
export function impossible(values: Record<CondId, boolean>): string | null {
  if (values.C4 && !values.C3) return "لا يمكن أن تكون النسبة بعيدة عن الحد وهي فوقه";
  if (values.C5 && !values.C2) return "من عمل ١٢ شهرًا تجاوز الحد الأدنى للقطاع";
  return null;
}

export interface FullColumn {
  number: number;
  values: Record<CondId, boolean>;
  rule: TableRule;
  impossible: string | null;
}

/** All 2^5 = 32 combinations, Y first, each with the simplified rule it falls under. */
export function fullTable(): FullColumn[] {
  const out: FullColumn[] = [];
  for (let n = 0; n < 32; n++) {
    const values = Object.fromEntries(IDS.map((id, i) => [id, ((n >> (4 - i)) & 1) === 0])) as Record<CondId, boolean>;
    out.push({ number: n + 1, values, rule: findRule(values), impossible: impossible(values) });
  }
  return out;
}

/** The tree: each condition in order; "no" ends at a rule, "yes" goes to the next condition. */
export const TREE: { cond: CondId; noRule: number }[] = [
  { cond: "C1", noRule: 1 },
  { cond: "C2", noRule: 2 },
  { cond: "C3", noRule: 3 },
  { cond: "C4", noRule: 4 },
  { cond: "C5", noRule: 5 },
];

const floor100 = (x: number) => Math.max(0, Math.floor(x / 100) * 100);

/** The largest amount that keeps the debt burden at or below a given ratio. */
export function amountForRatio(input: ApplicationInput, ratio: number, factor: number): number {
  return floor100(((ratio * input.income - input.obligations) * input.termMonths) / factor);
}

/** "What would change the decision": concrete numbers from the same rules. */
export function whatIf(input: ApplicationInput, r: EngineResult, rules: DecisionRules): string[] {
  const approveAt = r.limit - rules.reviewMargin;
  const approvalAmount = amountForRatio(input, approveAt - 0.0001, r.factor);
  switch (r.reasonCode) {
    case "LOW_INCOME":
      return [`لو كان الراتب ${formatSar(rules.minIncome)} أو أكثر لانتقل الطلب للشرط التالي (C2).`];
    case "SHORT_SERVICE": {
      const wait = minService(input.sector, rules) - input.serviceMonths;
      return [`بعد ${formatMonths(wait)} من الآن تكتمل مدة العمل المطلوبة، فيُعاد تقييم الطلب.`];
    }
    case "DBR_EXCEEDED":
      return [
        `بمبلغ ${formatSar(r.maxAmount)} أو أقل تصبح النسبة ضمن الحد (لكنها قد تحتاج مراجعة).`,
        approvalAmount > 0 ? `بمبلغ ${formatSar(approvalAmount)} أو أقل يُقبل الطلب مباشرة إذا تحققت بقية الشروط.` : "حتى بأقل مبلغ تبقى الالتزامات الحالية مرتفعة؛ سداد جزء منها يغيّر القرار.",
      ];
    case "DBR_NEAR_LIMIT":
      return [`بمبلغ ${formatSar(approvalAmount)} أو أقل تبتعد النسبة عن الحد ويُقبل الطلب مبدئيًا (إذا تحققت مدة العمل).`];
    case "SERVICE_UNDER_12":
      return [`بعد ${formatMonths(rules.reviewServiceMonths - input.serviceMonths)} من الآن لا يحتاج الطلب كشف حساب.`];
    default:
      return ["الطلب مقبول مبدئيًا؛ زيادة المبلغ فوق " + formatSar(approvalAmount) + " تحوله للمراجعة."];
  }
}
