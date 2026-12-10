import Link from "next/link";
import { logoutAction } from "@/app/actions";
import { getSession } from "@/lib/session";
import { Logo } from "./Logo";

const linkCls = "inline-flex min-h-11 items-center rounded-lg px-3 text-sm font-medium text-ink hover:bg-sand-2";

export async function SiteHeader() {
  const session = await getSession();
  return (
    <header className="border-b border-line bg-white/70 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-2">
        <Link href="/" aria-label="وافي: الصفحة الرئيسية"><Logo /></Link>
        <nav className="flex flex-wrap items-center gap-1">
          <Link className={linkCls} href="/apply">احسب أهليتي</Link>
          <Link className={linkCls} href="/model">النموذج المنطقي</Link>
          {session && <Link className={linkCls} href="/my-applications">طلباتي</Link>}
          {session?.role === "officer" && <Link className={linkCls} href="/officer">لوحة المحلل</Link>}
          {session ? (
            <form action={logoutAction}>
              <button className={`${linkCls} text-muted`} type="submit">خروج ({session.name})</button>
            </form>
          ) : (
            <Link className="inline-flex min-h-11 items-center rounded-lg bg-pine px-4 text-sm font-semibold text-sand hover:bg-pine-2" href="/login">دخول</Link>
          )}
        </nav>
      </div>
    </header>
  );
}
