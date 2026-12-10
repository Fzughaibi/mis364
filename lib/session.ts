import "server-only";
import { cookies } from "next/headers";
import { jwtVerify, SignJWT } from "jose";

// A signed (HS256) session cookie holding the user's id and role. Seven-day lifetime.
const COOKIE = "wafi_session";
const MAX_AGE = 60 * 60 * 24 * 7;

export type Role = "applicant" | "officer";
export interface SessionData {
  userId: number;
  role: Role;
  name: string;
}

function secret(): Uint8Array {
  const value = process.env.SESSION_SECRET;
  if (!value || value.length < 32) throw new Error("SESSION_SECRET must be set (at least 32 characters)");
  return new TextEncoder().encode(value);
}

export async function createSession(data: SessionData): Promise<void> {
  const token = await new SignJWT({ ...data })
    .setProtectedHeader({ alg: "HS256" })
    .setIssuedAt()
    .setExpirationTime(`${MAX_AGE}s`)
    .sign(secret());
  (await cookies()).set(COOKIE, token, {
    httpOnly: true, sameSite: "lax", secure: process.env.NODE_ENV === "production", path: "/", maxAge: MAX_AGE,
  });
}

export async function readSessionToken(token: string | undefined): Promise<SessionData | null> {
  if (!token) return null;
  try {
    const { payload } = await jwtVerify(token, secret());
    return { userId: Number(payload.userId), role: payload.role as Role, name: String(payload.name) };
  } catch {
    return null;
  }
}

export async function getSession(): Promise<SessionData | null> {
  return readSessionToken((await cookies()).get(COOKIE)?.value);
}

export async function destroySession(): Promise<void> {
  (await cookies()).delete(COOKIE);
}

export const SESSION_COOKIE = COOKIE;
