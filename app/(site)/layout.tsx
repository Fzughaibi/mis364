import { SiteHeader } from "@/components/SiteHeader";

export default function SiteLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col">
      <SiteHeader />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">{children}</main>
      <footer className="border-t border-line px-4 py-5 text-center text-xs text-muted">
        وافي: منصة تعليمية (حالة دراسية لمقرر نما ٣٦٤). البيانات تجريبية والقرار مبدئي ولا يمثل جهة تمويل حقيقية.
      </footer>
    </div>
  );
}
