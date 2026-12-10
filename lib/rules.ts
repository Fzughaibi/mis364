// Decision thresholds. The defaults are project assumptions, except the debt-burden limits
// (33.33% employees, 25% retirees) and the 60-month term, which follow SAMA's
// Responsible Lending Principles for Individual Customers. Officers edit them in /officer/rules.

export interface DecisionRules {
  version: number;
  minIncome: number; // SAR per month
  minServiceGov: number; // months
  minServicePrivate: number; // months
  reviewServiceMonths: number; // below this (non-retired) the application is reviewed
  dbrLimitEmployee: number; // ratio, 0.3333
  dbrLimitRetired: number; // ratio, 0.25
  reviewMargin: number; // ratio, 0.03 = the last 3 percentage points below the limit
  annualRate: number; // flat annual profit rate, ratio
  maxTermMonths: number;
  maxAmount: number; // SAR, sanity cap for the input form
}

export const DEFAULT_RULES: DecisionRules = {
  version: 1,
  minIncome: 3000,
  minServiceGov: 3,
  minServicePrivate: 6,
  reviewServiceMonths: 12,
  dbrLimitEmployee: 0.3333,
  dbrLimitRetired: 0.25,
  reviewMargin: 0.03,
  annualRate: 0.05,
  maxTermMonths: 60,
  maxAmount: 2_000_000,
};

/** Arabic labels for the rules settings page and the audit log. */
export const RULE_LABELS: Record<Exclude<keyof DecisionRules, "version">, string> = {
  minIncome: "الحد الأدنى للراتب (ريال)",
  minServiceGov: "أدنى مدة عمل للقطاع الحكومي (شهر)",
  minServicePrivate: "أدنى مدة عمل للقطاع الخاص (شهر)",
  reviewServiceMonths: "مدة العمل التي تحتاج مراجعة إذا قلّت عنها (شهر)",
  dbrLimitEmployee: "حد نسبة الاستقطاع للموظف",
  dbrLimitRetired: "حد نسبة الاستقطاع للمتقاعد",
  reviewMargin: "هامش المراجعة قبل الحد",
  annualRate: "هامش الربح السنوي الثابت",
  maxTermMonths: "أقصى مدة سداد (شهر)",
  maxAmount: "أقصى مبلغ تمويل يقبله النموذج (ريال)",
};

/** Settings shown as percentages in the UI (stored as ratios). */
export const RATIO_FIELDS = new Set<keyof DecisionRules>(["dbrLimitEmployee", "dbrLimitRetired", "reviewMargin", "annualRate"]);
