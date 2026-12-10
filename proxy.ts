import { NextResponse, type NextRequest } from "next/server";

// Optimistic check only: no session cookie -> login page. Pages still verify the
// signed session and the officer role on the server (lib/auth.ts).
export function proxy(request: NextRequest) {
  if (request.cookies.has("wafi_session")) return NextResponse.next();
  const url = new URL("/login", request.url);
  url.searchParams.set("next", request.nextUrl.pathname);
  return NextResponse.redirect(url);
}

export const config = {
  matcher: ["/officer/:path*", "/my-applications/:path*"],
};
