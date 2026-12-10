export function LogoMark({ size = 40 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <rect width="64" height="64" rx="16" fill="#12302d" />
      <circle cx="32" cy="32" r="22" fill="none" stroke="#f6f4ef" strokeOpacity=".35" strokeWidth="2" />
      <path d="M18 33l9 9 19-21" fill="none" stroke="#e7c27a" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Logo({ light = false }: { light?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark />
      <span className="leading-tight">
        <span className={`block text-2xl font-bold ${light ? "text-sand" : "text-pine"}`}>وافي</span>
        <span className={`block text-[11px] ${light ? "text-sand/70" : "text-muted"}`}>قرار تمويل واضح وسببه معه</span>
      </span>
    </span>
  );
}
