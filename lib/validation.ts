// Input validation (used by the form and again on the server).
import { z } from "zod";
import { DEFAULT_RULES } from "./rules";

const money = (label: string) =>
  z.coerce.number({ error: `${label}: أدخل رقمًا` }).finite().min(0, `${label}: لا يكون سالبًا`);

export const applicationSchema = z.object({
  income: money("الراتب").max(1_000_000, "الراتب: القيمة كبيرة جدًا"),
  obligations: money("الالتزامات").max(1_000_000, "الالتزامات: القيمة كبيرة جدًا"),
  serviceMonths: z.coerce.number().int("مدة العمل: رقم صحيح").min(0, "مدة العمل: لا تكون سالبة").max(600, "مدة العمل: القيمة كبيرة جدًا"),
  sector: z.enum(["gov", "private", "retired"], { error: "اختر جهة العمل" }),
  amount: money("مبلغ التمويل").min(1_000, "مبلغ التمويل: ١٬٠٠٠ ريال على الأقل").max(DEFAULT_RULES.maxAmount, "مبلغ التمويل: أكبر من المسموح"),
  termMonths: z.coerce.number().int("مدة السداد: رقم صحيح").min(6, "مدة السداد: ٦ أشهر على الأقل").max(DEFAULT_RULES.maxTermMonths, "مدة السداد: ٦٠ شهرًا كحد أقصى"),
});

export type ApplicationForm = z.infer<typeof applicationSchema>;

export const rulesSchema = z.object({
  minIncome: z.coerce.number().min(0).max(100_000),
  minServiceGov: z.coerce.number().int().min(0).max(60),
  minServicePrivate: z.coerce.number().int().min(0).max(60),
  reviewServiceMonths: z.coerce.number().int().min(0).max(120),
  dbrLimitEmployee: z.coerce.number().gt(0).max(1),
  dbrLimitRetired: z.coerce.number().gt(0).max(1),
  reviewMargin: z.coerce.number().min(0).max(0.2),
  annualRate: z.coerce.number().min(0).max(0.5),
  maxTermMonths: z.coerce.number().int().min(6).max(120),
  maxAmount: z.coerce.number().min(1_000).max(10_000_000),
}).refine((r) => r.reviewServiceMonths >= Math.max(r.minServiceGov, r.minServicePrivate), {
  message: "مدة المراجعة يجب أن تكون ≥ الحد الأدنى لمدة العمل",
}).refine((r) => r.reviewMargin < Math.min(r.dbrLimitEmployee, r.dbrLimitRetired), {
  message: "هامش المراجعة يجب أن يكون أصغر من حد الاستقطاع",
});
