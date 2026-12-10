"use client";

import Link from "next/link";
import { useActionState } from "react";
import { loginAction, registerAction, type FormState } from "@/app/actions";
import { Alert, Field, btnPrimary, inputCls } from "@/components/ui";

const initial: FormState = {};

export function LoginForm({ next }: { next?: string }) {
  const [state, action, pending] = useActionState(loginAction, initial);
  const fe = state.fieldErrors ?? {};
  return (
    <form action={action} className="space-y-4" noValidate>
      {state.error && <Alert tone="bad">{state.error}</Alert>}
      <input type="hidden" name="next" value={next ?? ""} />
      <Field label="البريد الإلكتروني" name="email" error={fe.email}>
        <input id="email" name="email" type="email" dir="ltr" autoComplete="email" required className={inputCls} aria-invalid={!!fe.email} />
      </Field>
      <Field label="كلمة المرور" name="password" error={fe.password}>
        <input id="password" name="password" type="password" dir="ltr" autoComplete="current-password" required className={inputCls} aria-invalid={!!fe.password} />
      </Field>
      <button className={`${btnPrimary} w-full`} disabled={pending}>{pending ? "جارٍ الدخول…" : "دخول"}</button>
      <p className="text-center text-sm text-muted">ليس لديك حساب؟ <Link className="font-semibold text-pine underline" href={`/register${next ? `?next=${encodeURIComponent(next)}` : ""}`}>أنشئ حساب متقدم</Link></p>
    </form>
  );
}

export function RegisterForm({ next }: { next?: string }) {
  const [state, action, pending] = useActionState(registerAction, initial);
  const fe = state.fieldErrors ?? {};
  return (
    <form action={action} className="space-y-4" noValidate>
      {state.error && <Alert tone="bad">{state.error}</Alert>}
      <input type="hidden" name="next" value={next ?? ""} />
      <Field label="الاسم" name="name" error={fe.name}>
        <input id="name" name="name" autoComplete="name" required className={inputCls} aria-invalid={!!fe.name} />
      </Field>
      <Field label="البريد الإلكتروني" name="email" error={fe.email}>
        <input id="email" name="email" type="email" dir="ltr" autoComplete="email" required className={inputCls} aria-invalid={!!fe.email} />
      </Field>
      <Field label="كلمة المرور" name="password" hint="٨ أحرف على الأقل" error={fe.password}>
        <input id="password" name="password" type="password" dir="ltr" autoComplete="new-password" required className={inputCls} aria-invalid={!!fe.password} />
      </Field>
      <button className={`${btnPrimary} w-full`} disabled={pending}>{pending ? "جارٍ الإنشاء…" : "إنشاء الحساب"}</button>
      <p className="text-center text-sm text-muted">لديك حساب؟ <Link className="font-semibold text-pine underline" href="/login">سجّل الدخول</Link></p>
    </form>
  );
}
