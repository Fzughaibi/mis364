import "server-only";
import { redirect } from "next/navigation";
import { getSession, type SessionData } from "./session";

/** The signed-in user, or a redirect to /login (with a return path). */
export async function requireUser(next = "/"): Promise<SessionData> {
  const session = await getSession();
  if (!session) redirect(`/login?next=${encodeURIComponent(next)}`);
  return session;
}

/** Officers only; applicants are sent home. */
export async function requireOfficer(): Promise<SessionData> {
  const session = await requireUser("/officer");
  if (session.role !== "officer") redirect("/");
  return session;
}
