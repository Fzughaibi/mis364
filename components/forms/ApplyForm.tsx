"use client";

import Link from "next/link";
import { useActionState, useMemo, useState } from "react";
import { submitApplicationAction, type FormState } from "@/app/actions";
import { Explanation } from "@/components/Explanation";
import { ResultCard } from "@/components/ResultCard";
import { Alert, Card, Field, btnGhost, btnPrimary, inputCls } from "@/components/ui";
import { decide, type ApplicationInput } from "@/lib/decision-engine";
import { normalizeDigits } from "@/lib/format";
import type { DecisionRules } from "@/lib/rules";
import { applicationSchema } from "@/lib/validation";

export type ApplyValues = Record<"income" | "obligations" | "serviceMonths" | "amount" | "termMonths", string> & { sector: string };

const NUMERIC: { name: keyof Omit<ApplyValues, "sector">; label: string; hint: string; unit: string }[] = [
  { name: "income", label: "الراتب الشهري الإجمالي (أو المعاش)", hint: "قبل الاستقطاعات", unit: "ريال" },
  { name: "obligations", label: "الالتزامات الشهرية الحالية", hint: "مجموع أقساطك الحالية، اكتب ٠ إن لم يوجد", unit: "ريال" },
  { name: "serviceMonths", label: "مدة العمل لدى جهتك الحالية", hint: "بالأشهر", unit: "شهر" },
  { name: "amount", label: "مبلغ التمويل المطلوب", hint: "١٬٠٠٠ ريال على الأقل", unit: "ريال" },
  { name: "termMonths", label: "مدة السداد", hint: "من ٦ إلى ٦٠ شهرًا", unit: "شهر" },
];

const SECTORS = [
  { value: "gov", label: "حكومي" },
  { value: "private", label: "خاص" },
  { value: "retired", label: "متقاعد" },
];

const initial: FormState = {};

export function ApplyForm({ rules, initialValues, signedIn }: { rules: DecisionRules; initialValues: ApplyValues; signedIn: boolean }) {
  const [values, setValues] = useState<ApplyValues>(initialValues);
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const [showWhy, setShowWhy] = useState(false);
  const [state, action, pending] = useActionState(submitApplicationAction, initial);

  const normalized = useMemo(
    () => Object.fromEntries(Object.entries(values).map(([k, v]) => [k, k === "sector" ? v : normalizeDigits(v)])) as ApplyValues,
    [values],
  );
  const parsed = useMemo(() => applicationSchema.safeParse(normalized), [normalized]);
  const errors = useMemo(() => {
    const out: Record<string, string> = {};
    if (!parsed.success) for (const i of parsed.error.issues) out[String(i.path[0])] ??= i.message;
    if (parsed.success && parsed.data.termMonths > rules.maxTermMonths) out.termMonths = `مدة السداد: ${rules.maxTermMonths} شهرًا كحد أقصى`;
    return { ...out, ...(state.fieldErrors ?? {}) };
  }, [parsed, rules.maxTermMonths, state.fieldErrors]);
  const valid = parsed.success && Object.keys(errors).length === 0;
  const input: ApplicationInput | null = parsed.success ? parsed.data : null;
  const result = useMemo(() => (valid && input ? decide(input, rules) : null), [valid, input, rules]);

  const set = (name: string, v: string) => setValues((s) => ({ ...s, [name]: v }));
  const query = new URLSearchParams(normalized).toString();

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
      <Card>
        <form action={action} noValidate className="space-y-4">
          {Object.entries(normalized).map(([k, v]) => <input key={k} type="hidden" name={k} value={v} />)}
          <fieldset>
            <legend className="mb-1 text-sm font-semibold">جهة العمل</legend>
            <div className="grid grid-cols-3 gap-2" role="radiogroup">
              {SECTORS.map((s) => (
                <label key={s.value} className={`flex min-h-11 cursor-pointer items-center justify-center rounded-lg border text-sm font-semibold ${values.sector === s.value ? "border-pine bg-pine text-sand" : "border-line bg-white hover:bg-sand-2"}`}>
                  <input type="radio" className="sr-only" name="sector-choice" value={s.value} checked={values.sector === s.value} onChange={() => set("sector", s.value)} />
                  {values.sector === s.value && <span aria-hidden="true" className="ml-1">✓</span>}{s.label}
                </label>
              ))}
            </div>
            {values.sector === "retired" && <p className="mt-1 text-xs text-muted">للمتقاعد: حد الاستقطاع ٢٥٪ ولا تُشترط مدة عمل.</p>}
          </fieldset>
          {NUMERIC.map((f) => {
            const err = touched[f.name] ? errors[f.name] : undefined;
            return (
              <Field key={f.name} label={f.label} name={f.name} hint={f.hint} error={err}>
                <div className="relative">
                  <input
                    id={f.name}
                    inputMode="decimal"
                    autoComplete="off"
                    value={values[f.name]}
                    onChange={(e) => set(f.name, e.target.value)}
                    onBlur={() => setTouched((t) => ({ ...t, [f.name]: true }))}
                    aria-invalid={!!err}
                    aria-describedby={err ? `${f.name}-error` : `${f.name}-hint`}
                    className={`${inputCls} pl-14`}
                  />
                  <span className="pointer-events-none absolute inset-y-0 left-3 flex items-center text-sm text-muted">{f.unit}</span>
                </div>
              </Field>
            );
          })}
          {state.error && <Alert tone="bad">{state.error}</Alert>}
          {signedIn ? (
            <button className={`${btnPrimary} w-full`} disabled={!valid || pending}>{pending ? "جارٍ الإرسال…" : "أرسل الطلب"}</button>
          ) : (
            <div className="space-y-2">
              <Link href={`/login?next=${encodeURIComponent(`/apply?${query}`)}`} className={`${btnPrimary} w-full`}>سجّل الدخول لإرسال الطلب</Link>
              <p className="text-center text-xs text-muted">الحساب والشرح متاحان بلا تسجيل؛ التسجيل لإرسال الطلب ومتابعته فقط.</p>
            </div>
          )}
        </form>
      </Card>

      <div className="space-y-4" aria-live="polite">
        {result && input ? (
          <>
            <ResultCard result={result} />
            <button type="button" className={`${btnGhost} w-full`} aria-expanded={showWhy} aria-controls="why" onClick={() => setShowWhy((v) => !v)}>
              {showWhy ? "إخفاء الشرح" : "لماذا هذا القرار؟"}
            </button>
            {showWhy && (
              <Card><div id="why"><Explanation input={input} result={result} rules={rules} /></div></Card>
            )}
          </>
        ) : (
          <Card className="text-center text-muted">
            <p className="py-10">أكمل البيانات بأرقام صحيحة لتظهر النتيجة هنا مباشرة.</p>
          </Card>
        )}
      </div>
    </div>
  );
}
