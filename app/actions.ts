"use server";

import bcrypt from "bcryptjs";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";
import { applicationData } from "@/lib/applications";
import { audit } from "@/lib/audit";
import { requireOfficer } from "@/lib/auth";
import { prisma } from "@/lib/db";
import { decide } from "@/lib/decision-engine";
import { getActiveRules } from "@/lib/rules-store";
import { createSession, destroySession, getSession } from "@/lib/session";
import { applicationSchema, rulesSchema } from "@/lib/validation";

export interface FormState {
  error?: string;
  fieldErrors?: Record<string, string>;
  ok?: string;
}

/** Only local paths are allowed as a return target after login. */
function safeNext(value: FormDataEntryValue | null, fallback: string): string {
  const s = typeof value === "string" ? value : "";
  return s.startsWith("/") && !s.startsWith("//") ? s : fallback;
}

function fieldErrors(error: z.ZodError): Record<string, string> {
  const out: Record<string, string> = {};
  for (const issue of error.issues) {
    const key = String(issue.path[0] ?? "_");
    if (!out[key]) out[key] = issue.message;
  }
  return out;
}

const loginSchema = z.object({
  email: z.string().trim().toLowerCase().email("أدخل بريدًا إلكترونيًا صحيحًا"),
  password: z.string().min(1, "أدخل كلمة المرور"),
});

export async function loginAction(_prev: FormState, formData: FormData): Promise<FormState> {
  const parsed = loginSchema.safeParse({ email: formData.get("email"), password: formData.get("password") });
  if (!parsed.success) return { fieldErrors: fieldErrors(parsed.error) };
  const user = await prisma.user.findUnique({ where: { email: parsed.data.email } });
  if (!user || !(await bcrypt.compare(parsed.data.password, user.passwordHash))) {
    return { error: "البريد أو كلمة المرور غير صحيحة." };
  }
  await createSession({ userId: user.id, role: user.role as "applicant" | "officer", name: user.name });
  await audit({ userId: user.id, action: "auth.login", entity: "user", entityId: user.id });
  redirect(safeNext(formData.get("next"), user.role === "officer" ? "/officer" : "/my-applications"));
}

const registerSchema = z.object({
  name: z.string().trim().min(2, "الاسم: حرفان على الأقل").max(80, "الاسم طويل جدًا"),
  email: z.string().trim().toLowerCase().email("أدخل بريدًا إلكترونيًا صحيحًا"),
  password: z.string().min(8, "كلمة المرور: ٨ أحرف على الأقل").max(100),
});

export async function registerAction(_prev: FormState, formData: FormData): Promise<FormState> {
  const parsed = registerSchema.safeParse({
    name: formData.get("name"), email: formData.get("email"), password: formData.get("password"),
  });
  if (!parsed.success) return { fieldErrors: fieldErrors(parsed.error) };
  const exists = await prisma.user.findUnique({ where: { email: parsed.data.email } });
  if (exists) return { fieldErrors: { email: "هذا البريد مسجّل مسبقًا، سجّل الدخول." } };
  const user = await prisma.user.create({
    data: {
      name: parsed.data.name,
      email: parsed.data.email,
      passwordHash: await bcrypt.hash(parsed.data.password, 10),
      role: "applicant", // officers are created only by the seed
    },
  });
  await createSession({ userId: user.id, role: "applicant", name: user.name });
  await audit({ userId: user.id, action: "auth.register", entity: "user", entityId: user.id, after: { name: user.name, email: user.email } });
  redirect(safeNext(formData.get("next"), "/apply"));
}

export async function logoutAction(): Promise<void> {
  await destroySession();
  redirect("/");
}

export async function submitApplicationAction(_prev: FormState, formData: FormData): Promise<FormState> {
  const session = await getSession();
  if (!session) return { error: "سجّل الدخول أولًا لإرسال الطلب، أما الحساب فمتاح بلا تسجيل." };
  const rules = await getActiveRules();
  const parsed = applicationSchema
    .refine((v) => v.termMonths <= rules.maxTermMonths, { path: ["termMonths"], message: `مدة السداد: ${rules.maxTermMonths} شهرًا كحد أقصى` })
    .refine((v) => v.amount <= rules.maxAmount, { path: ["amount"], message: "مبلغ التمويل: أكبر من المسموح" })
    .safeParse(Object.fromEntries(formData));
  if (!parsed.success) return { fieldErrors: fieldErrors(parsed.error) };
  const input = parsed.data;
  const result = decide(input, rules); // the server recomputes; the browser's result is never trusted
  const app = await prisma.application.create({
    data: {
      applicantId: session.userId,
      ...applicationData(input, result, rules),
      decisions: { create: { kind: "auto", outcome: result.status, note: result.message } },
    },
  });
  await audit({
    userId: session.userId, action: "application.submit", entity: "application", entityId: app.id,
    after: { status: result.status, rule: result.rule, rulesVersion: rules.version },
  });
  revalidatePath("/my-applications");
  revalidatePath("/officer");
  redirect(`/my-applications?new=${app.id}`);
}

const manualSchema = z.object({
  applicationId: z.coerce.number().int().positive(),
  outcome: z.enum(["approved", "documents", "rejected"]),
  note: z.string().trim().max(500, "الملاحظة طويلة جدًا").optional().default(""),
});

export async function manualDecisionAction(_prev: FormState, formData: FormData): Promise<FormState> {
  const officer = await requireOfficer();
  const parsed = manualSchema.safeParse({
    applicationId: formData.get("applicationId"), outcome: formData.get("outcome"), note: formData.get("note") ?? "",
  });
  if (!parsed.success) return { error: parsed.error.issues[0]?.message ?? "بيانات غير صحيحة" };
  const { applicationId, outcome, note } = parsed.data;
  if (outcome !== "approved" && note.length < 3) {
    return { fieldErrors: { note: "اكتب ملاحظة توضح سبب الرفض أو المستندات المطلوبة." } };
  }
  const app = await prisma.application.findUnique({ where: { id: applicationId } });
  if (!app) return { error: "الطلب غير موجود." };
  await prisma.$transaction([
    prisma.decision.create({ data: { applicationId, kind: "manual", outcome, decidedById: officer.userId, note: note || null } }),
    prisma.application.update({ where: { id: applicationId }, data: { finalStatus: outcome } }),
  ]);
  await audit({
    userId: officer.userId, action: "decision.manual", entity: "application", entityId: applicationId,
    before: { autoStatus: app.autoStatus, finalStatus: app.finalStatus }, after: { finalStatus: outcome, note },
  });
  revalidatePath(`/officer/applications/${applicationId}`);
  revalidatePath("/officer");
  return { ok: "حُفظ القرار اليدوي وسُجّل في سجل التدقيق." };
}

const PERCENT_FIELDS = ["dbrLimitEmployee", "dbrLimitRetired", "reviewMargin", "annualRate"] as const;

export async function updateRulesAction(_prev: FormState, formData: FormData): Promise<FormState> {
  const officer = await requireOfficer();
  const raw: Record<string, unknown> = Object.fromEntries(formData);
  // Ratio fields are typed as percentages in the form (33.33 -> 0.3333).
  for (const key of PERCENT_FIELDS) {
    const n = Number(raw[key]);
    raw[key] = Number.isFinite(n) && String(raw[key]).trim() !== "" ? Math.round(n * 100) / 10_000 : raw[key];
  }
  const parsed = rulesSchema.safeParse(raw);
  if (!parsed.success) return { error: parsed.error.issues[0]?.message ?? "قيم غير صحيحة" };
  const current = await getActiveRules();
  const before: Omit<typeof current, "version"> = { ...current };
  delete (before as Partial<typeof current>).version;
  const afterData = parsed.data;
  const changed = Object.keys(afterData).filter((k) => afterData[k as keyof typeof afterData] !== before[k as keyof typeof before]);
  if (changed.length === 0) return { error: "لم تتغير أي قيمة." };
  const version = current.version + 1;
  await prisma.decisionRules.create({ data: { version, data: JSON.stringify(afterData), createdById: officer.userId } });
  await audit({
    userId: officer.userId, action: "rules.update", entity: "rules", entityId: version,
    before: Object.fromEntries(changed.map((k) => [k, before[k as keyof typeof before]])),
    after: Object.fromEntries(changed.map((k) => [k, afterData[k as keyof typeof afterData]])),
  });
  revalidatePath("/", "layout");
  return { ok: `حُفظت القواعد (الإصدار ${version.toLocaleString("ar-SA")}). الطلبات السابقة تبقى بقواعد إصدارها.` };
}
