import type { Metadata } from "next";
import { RegisterForm } from "@/components/forms/AuthForms";
import { Card } from "@/components/ui";

export const metadata: Metadata = { title: "إنشاء حساب | وافي" };

export default async function RegisterPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  return (
    <div className="mx-auto max-w-md">
      <h1 className="mb-1 text-2xl font-bold text-pine">إنشاء حساب متقدم</h1>
      <p className="mb-4 text-sm text-muted">الحساب لإرسال الطلب ومتابعته فقط. بيانات تجريبية، لا تكتب بيانات حقيقية.</p>
      <Card><RegisterForm next={next} /></Card>
    </div>
  );
}
