/**
 * @fileoverview Mock auth helpers — cookie-based role assignment for the
 * HireJays demo. There is NO real password verification; clicking "Sign in
 * as Recruiter" or "Continue as Candidate" on /login simply writes the
 * `hirejays_role` cookie + a couple of identity cookies and redirects.
 *
 * Why cookies (not localStorage)? Because Next.js middleware (the auth
 * gate that protects /dashboard and /portal) only sees cookies — it cannot
 * read browser storage. Cookies also Just Work for SSR via next/headers.
 *
 * Public surface:
 *   - signIn(role, email)        — client-side; sets cookies, redirects.
 *   - signOut()                  — client-side; clears cookies, redirects.
 *   - getCurrentUserClient()     — client-side; reads document.cookie.
 *   - getCurrentUserServer()     — server component / route handler use.
 *   - getCurrentUser()           — auto-picks the right one for the env.
 */

export type UserRole = "recruiter" | "candidate";

export interface AuthUser {
  role: UserRole;
  email: string;
  name: string;
}

const COOKIE_ROLE = "hirejays_role";
const COOKIE_EMAIL = "hirejays_email";
const COOKIE_NAME = "hirejays_user_name";

// 30 days — enough for a multi-session demo without re-login fatigue.
const COOKIE_MAX_AGE = 60 * 60 * 24 * 30;

/**
 * Title-cases the part of the email before "@" so "karthik.iyer" becomes
 * "Karthik Iyer". Falls back to the raw local part if anything is unusual.
 */
export function deriveNameFromEmail(email: string): string {
  const local = email.split("@")[0] ?? email;
  if (!local) return email;
  return local
    .split(/[._-]+/)
    .filter(Boolean)
    .map((p) => p.charAt(0).toUpperCase() + p.slice(1).toLowerCase())
    .join(" ");
}

/* ------------------------------------------------------------------ */
/* Client helpers                                                      */
/* ------------------------------------------------------------------ */

function setCookie(name: string, value: string, maxAgeSeconds: number): void {
  if (typeof document === "undefined") return;
  // SameSite=Lax + Path=/ so middleware sees it on every navigation.
  // Encoded so values with spaces (the derived name) survive a round-trip.
  document.cookie = `${name}=${encodeURIComponent(value)}; Path=/; Max-Age=${maxAgeSeconds}; SameSite=Lax`;
}

function clearCookie(name: string): void {
  if (typeof document === "undefined") return;
  document.cookie = `${name}=; Path=/; Max-Age=0; SameSite=Lax`;
}

function readCookieClient(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  if (!match) return null;
  const raw = match.substring(name.length + 1);
  try {
    return decodeURIComponent(raw);
  } catch {
    return raw;
  }
}

/**
 * Client-side sign in. Sets cookies, then hard-navigates to the destination
 * so middleware re-evaluates with the fresh cookies in place.
 */
export function signIn(role: UserRole, email: string): void {
  const name = deriveNameFromEmail(email);
  setCookie(COOKIE_ROLE, role, COOKIE_MAX_AGE);
  setCookie(COOKIE_EMAIL, email, COOKIE_MAX_AGE);
  setCookie(COOKIE_NAME, name, COOKIE_MAX_AGE);
  const dest = role === "recruiter" ? "/dashboard" : "/portal";
  if (typeof window !== "undefined") {
    window.location.assign(dest);
  }
}

/**
 * Client-side sign out. Clears cookies and bounces to /login.
 */
export function signOut(): void {
  clearCookie(COOKIE_ROLE);
  clearCookie(COOKIE_EMAIL);
  clearCookie(COOKIE_NAME);
  if (typeof window !== "undefined") {
    window.location.assign("/login");
  }
}

/**
 * Read the current user from client cookies. Returns null when no role
 * cookie is set (anonymous visitor) or when the role value is unknown.
 */
export function getCurrentUserClient(): AuthUser | null {
  const role = readCookieClient(COOKIE_ROLE);
  const email = readCookieClient(COOKIE_EMAIL) ?? "";
  const name = readCookieClient(COOKIE_NAME) ?? deriveNameFromEmail(email);
  if (role !== "recruiter" && role !== "candidate") return null;
  if (!email) return null;
  return { role, email, name };
}

/* ------------------------------------------------------------------ */
/* Server helpers                                                      */
/* ------------------------------------------------------------------ */

/**
 * Server-component reader. Imports next/headers lazily because it is not
 * available in the browser bundle.
 */
export async function getCurrentUserServer(): Promise<AuthUser | null> {
  // Dynamic import keeps next/headers out of the client bundle.
  const { cookies } = await import("next/headers");
  const store = await cookies();
  const role = store.get(COOKIE_ROLE)?.value;
  const email = store.get(COOKIE_EMAIL)?.value ?? "";
  const name = store.get(COOKIE_NAME)?.value ?? (email ? deriveNameFromEmail(email) : "");
  if (role !== "recruiter" && role !== "candidate") return null;
  if (!email) return null;
  return { role, email, name };
}

/**
 * Environment-aware getter. Use freely from either server components or
 * client components — the runtime check picks the right implementation.
 */
export async function getCurrentUser(): Promise<AuthUser | null> {
  if (typeof window === "undefined") {
    return getCurrentUserServer();
  }
  return getCurrentUserClient();
}

/** Cookie names exported so middleware (which cannot import from "use client" modules safely) can stay in sync. */
export const AUTH_COOKIES = {
  role: COOKIE_ROLE,
  email: COOKIE_EMAIL,
  name: COOKIE_NAME,
} as const;
