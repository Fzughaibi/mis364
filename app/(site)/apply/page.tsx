import type { Metadata } from "next";
import { ApplyForm, type ApplyValues } from "@/components/forms/ApplyForm";
import { getActiveRules } from "@/lib/rules-store";
import { getSession } from "@/lib/session";

export const metadata: Metadata = { title: "احسب أهليتي | وافي" };

const DEFAULTS: ApplyValues = { income: "12000", obligations: "1500", serviceMonths: "24", sector: "gov", amount: "100000", termMonths: "60" };

export default async function ApplyPage({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) {
  const [sp, rules, session] = await Promise.all([searchParams, getActiveRules(), getSession()]);
  const values = Object.fromEntries(
    Object.entries(DEFAULTS).map(([k, v]) => [k, typeof sp[k] === "string" && sp[k]!.length < 20 ? sp[k]! : v]),
  ) as ApplyValues;
  if (!["gov", "private", "retired"].includes(values.sector)) values.sector = "gov";
  return (
    <div>
      <h1 className="mb-1 text-2xl font-bold text-pine">احسب أهليتي للتمويل</h1>
      <p className="mb-6 text-muted">النتيجة تتحدث أثناء الكتابة. هامش الربح ثابت {(rules.annualRate * 100).toLocaleString("ar-SA")}٪ سنويًا (قواعد الإصدار {rules.version.toLocaleString("ar-SA")}).</p>
      <ApplyForm rules={rules} initialValues={values} signedIn={!!session} />
    </div>
  );
}
