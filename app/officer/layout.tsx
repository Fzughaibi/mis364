import Link from "next/link";
import { logoutAction } from "@/app/actions";
import { Logo } from "@/components/Logo";
import { OfficerNav } from "@/components/OfficerNav";
import { requireOfficer } from "@/lib/auth";

export default async function OfficerLayout({ children }: { children: React.ReactNode }) {
  const officer = await requireOfficer();
  return (
    <div className="min-h-screen md:grid md:grid-cols-[15rem_1fr]">
      <aside className="bg-pine p-4 text-sand md:sticky md:top-0 md:flex md:h-screen md:flex-col">
        <Link href="/officer" className="mb-4 block"><Logo light /></Link>
        <OfficerNav />
        <div className="mt-4 border-t border-sand/15 pt-4 text-sm md:mt-auto">
          <p className="mb-2 text-sand/80">{officer.name}</p>
          <form action={logoutAction}>
            <button className="min-h-11 w-full rounded-lg border border-sand/25 px-3 text-sand hover:bg-pine-2">تسجيل الخروج</button>
          </form>
        </div>
      </aside>
      <main className="min-w-0 p-4 md:p-8">{children}</main>
    </div>
  );
}
