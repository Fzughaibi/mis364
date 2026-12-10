import Link from "next/link";
import { Card, btnGhost, btnPrimary } from "@/components/ui";
import { CONDITIONS } from "@/lib/decision-model";

export default function Home() {
  return (
    <div className="space-y-10">
      <section className="grid items-center gap-8 md:grid-cols-[1.3fr_1fr]">
        <div>
          <p className="mb-2 text-sm font-semibold text-gold">التمويل الشخصي بالقواعد، لا بالتخمين</p>
          <h1 className="mb-4 text-3xl font-bold leading-snug text-pine md:text-4xl">اعرف أهليتك للتمويل في ثوانٍ، واعرف السبب</h1>
          <p className="mb-6 max-w-xl text-lg text-muted">
            أدخل راتبك والتزاماتك ومدة عملك والمبلغ الذي تحتاجه. يطبّق وافي خمسة شروط بالترتيب، ويعطيك قرارًا فوريًا
            (مقبول، أو تحت المراجعة، أو مرفوض) مع سبب واحد واضح، وأقصى مبلغ يناسب راتبك.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link href="/apply" className={btnPrimary}>احسب أهليتي</Link>
            <Link href="/model" className={btnGhost}>كيف يُتخذ القرار؟</Link>
          </div>
        </div>
        <Card>
          <h2 className="mb-3 font-bold text-pine">الشروط الخمسة بالترتيب</h2>
          <ol className="space-y-2 text-sm">
            {CONDITIONS.map((c) => (
              <li key={c.id} className="flex gap-2">
                <span dir="ltr" className="num shrink-0 rounded bg-sand-2 px-1.5 font-mono text-xs leading-6">{c.id}</span>
                <span>{c.question}</span>
              </li>
            ))}
          </ol>
          <p className="mt-3 text-xs text-muted">أول شرط لا يتحقق يحدد القرار. حدود الاستقطاع من مبادئ الإقراض المسؤول (ساما).</p>
        </Card>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        {[
          ["١", "أدخل بياناتك", "النتيجة تتحدث مع كل رقم تكتبه، بلا تسجيل."],
          ["٢", "اقرأ السبب", "زر «لماذا هذا القرار؟» يعرض الشروط والقاعدة ومسار الشجرة وما يغيّر القرار."],
          ["٣", "أرسل الطلب", "سجّل الدخول وأرسل، ويراجعه محلل الائتمان ويعتمده أو يطلب مستندات أو يرفضه."],
        ].map(([n, t, d]) => (
          <Card key={n}>
            <span className="mb-2 inline-flex h-9 w-9 items-center justify-center rounded-full bg-pine font-bold text-sand">{n}</span>
            <h3 className="mb-1 font-bold">{t}</h3>
            <p className="text-sm text-muted">{d}</p>
          </Card>
        ))}
      </section>

      <Card className="border-dashed">
        <h2 className="mb-2 font-bold text-pine">حسابات تجريبية للعرض</h2>
        <div className="grid gap-2 text-sm md:grid-cols-2">
          <p>محلل الائتمان: <bdi dir="ltr" className="font-mono">officer@wafi.demo</bdi></p>
          <p>متقدم: <bdi dir="ltr" className="font-mono">applicant@wafi.demo</bdi></p>
          <p>كلمة المرور للحسابين: <bdi dir="ltr" className="font-mono">Wafi@1234</bdi></p>
          <p>أو أنشئ حساب متقدم جديد من <Link className="font-semibold text-pine underline" href="/register">صفحة التسجيل</Link>.</p>
        </div>
      </Card>
    </div>
  );
}
