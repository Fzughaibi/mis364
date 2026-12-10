// Arabic wording for audit entries (shared by the audit page).
import { formatNumber, formatPercent, formatSar } from "./format";
import { RATIO_FIELDS, RULE_LABELS, type DecisionRules } from "./rules";

export const ACTION_LABEL: Record<string, string> = {
  "auth.login": "تسجيل دخول",
  "auth.register": "إنشاء حساب",
  "application.submit": "إرسال طلب",
  "decision.auto": "قرار آلي",
  "decision.manual": "قرار يدوي",
  "rules.update": "تعديل القواعد",
  "rules.create": "إنشاء القواعد",
};

const STATUS: Record<string, string> = {
  approved: "مقبول", review: "تحت المراجعة", rejected: "مرفوض", documents: "مطلوب مستندات",
};

function fmtValue(key: string, v: unknown): string {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "number") {
    if (RATIO_FIELDS.has(key as keyof DecisionRules) || key === "dbr") return formatPercent(v);
    if (key === "minIncome" || key === "maxAmount" || key === "amount") return formatSar(v);
    return formatNumber(v);
  }
  if (typeof v === "string") return STATUS[v] ?? v;
  return JSON.stringify(v);
}

const KEY_LABEL: Record<string, string> = {
  ...RULE_LABELS, status: "الحالة", autoStatus: "القرار الآلي", finalStatus: "قرار المحلل", note: "الملاحظة",
  rule: "القاعدة", rulesVersion: "إصدار القواعد", name: "الاسم", email: "البريد", version: "الإصدار",
};

/** "key: before → after" lines from the stored JSON. */
export function describeChange(before: string | null, after: string | null): string[] {
  const b = before ? (JSON.parse(before) as Record<string, unknown>) : {};
  const a = after ? (JSON.parse(after) as Record<string, unknown>) : {};
  const keys = Array.from(new Set([...Object.keys(b), ...Object.keys(a)]));
  return keys.map((k) => {
    const label = KEY_LABEL[k] ?? k;
    if (!(k in b)) return `${label}: ${fmtValue(k, a[k])}`;
    return `${label}: ${fmtValue(k, b[k])} ← ${fmtValue(k, a[k])}`;
  });
}
