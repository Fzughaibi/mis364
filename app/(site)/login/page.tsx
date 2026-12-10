import type { Metadata } from "next";
import { LoginForm } from "@/components/forms/AuthForms";
import { Card } from "@/components/ui";

export const metadata: Metadata = { title: "دخول | وافي" };

export default async function LoginPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  return (
    <div className="mx-auto max-w-md">
      <h1 className="mb-4 text-2xl font-bold text-pine">تسجيل الدخول</h1>
      <Card><LoginForm next={next} /></Card>
      <p className="mt-4 rounded-lg bg-sand-2 p-3 text-sm">
        للتجربة: <bdi dir="ltr" className="font-mono">officer@wafi.demo</bdi> (محلل) أو <bdi dir="ltr" className="font-mono">applicant@wafi.demo</bdi> (متقدم)، وكلمة المرور <bdi dir="ltr" className="font-mono">Wafi@1234</bdi>
      </p>
    </div>
  );
}
