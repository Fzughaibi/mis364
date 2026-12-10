"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/officer", label: "الطلبات", icon: "▤" },
  { href: "/officer/rules", label: "قواعد القرار", icon: "⚙" },
  { href: "/officer/audit", label: "سجل التدقيق", icon: "⌚" },
  { href: "/model", label: "النموذج المنطقي", icon: "⌥" },
  { href: "/apply", label: "واجهة المتقدم", icon: "↗" },
];

export function OfficerNav() {
  const path = usePathname();
  return (
    <nav className="flex gap-1 overflow-x-auto md:flex-col">
      {LINKS.map((l) => {
        const active = l.href === "/officer" ? path === "/officer" || path.startsWith("/officer/applications") : path.startsWith(l.href);
        return (
          <Link
            key={l.href}
            href={l.href}
            aria-current={active ? "page" : undefined}
            className={`flex min-h-11 shrink-0 items-center gap-2 rounded-lg px-3 text-sm font-medium ${active ? "bg-sand text-pine" : "text-sand/85 hover:bg-pine-2"}`}
          >
            <span aria-hidden="true" className="w-4 text-center">{l.icon}</span>{l.label}
          </Link>
        );
      })}
    </nav>
  );
}
