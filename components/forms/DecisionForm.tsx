"use client";

import { useActionState } from "react";
import { manualDecisionAction, type FormState } from "@/app/actions";
import { Alert } from "@/components/ui";

const initial: FormState = {};
const btn = "inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-lg px-4 font-semibold disabled:opacity-60";

export function DecisionForm({ applicationId }: { applicationId: number }) {
  const [state, action, pending] = useActionState(manualDecisionAction, initial);
  const noteErr = state.fieldErrors?.note;
  return (
    <form action={action} className="space-y-3">
      <input type="hidden" name="applicationId" value={applicationId} />
      <div>
        <label htmlFor="note" className="mb-1 block text-sm font-semibold">ملاحظة المحلل</label>
        <textarea
          id="note" name="note" rows={3} maxLength={500}
          placeholder="مطلوبة عند الرفض أو طلب المستندات، مثل: كشف حساب آخر ٣ أشهر"
          aria-invalid={!!noteErr} aria-describedby={noteErr ? "note-error" : undefined}
          className="block w-full rounded-lg border border-line bg-white p-3 aria-[invalid=true]:border-bad"
        />
        {noteErr && <p id="note-error" role="alert" className="mt-1 text-sm text-bad">✕ {noteErr}</p>}
      </div>
      <div className="flex flex-wrap gap-2">
        <button name="outcome" value="approved" disabled={pending} className={`${btn} bg-ok text-white hover:brightness-110`}><span aria-hidden="true">✓</span>اعتماد</button>
        <button name="outcome" value="documents" disabled={pending} className={`${btn} border border-info/40 bg-info-soft text-info hover:brightness-95`}><span aria-hidden="true">📄</span>طلب مستندات</button>
        <button name="outcome" value="rejected" disabled={pending} className={`${btn} border border-bad/40 bg-bad-soft text-bad hover:brightness-95`}><span aria-hidden="true">✕</span>رفض</button>
      </div>
      {state.error && <Alert tone="bad">{state.error}</Alert>}
      {state.ok && <Alert tone="ok">{state.ok}</Alert>}
    </form>
  );
}
