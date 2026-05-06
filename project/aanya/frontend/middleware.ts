/**
 * @fileoverview Auth gate middleware. Runs on every request to /dashboard/*
 * or /portal/* and bounces unauthenticated visitors (or users with the wrong
 * role) to /login. The matcher below makes sure we don't burn cycles on
 * static assets, the landing page, or /login itself.
 *
 * Cookies are inspected by name only — middleware runs at the edge with a
 * limited Node runtime and we keep the surface tiny.
 */
import { NextResponse, type NextRequest } from "next/server";

const ROLE_COOKIE = "hirejays_role";

export function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;
  const role = req.cookies.get(ROLE_COOKIE)?.value;

  // Recruiter-only surface.
  if (pathname === "/dashboard" || pathname.startsWith("/dashboard/")) {
    if (role !== "recruiter") {
      const url = req.nextUrl.clone();
      url.pathname = "/login";
      url.searchParams.set("from", pathname);
      return NextResponse.redirect(url);
    }
  }

  // Candidate-only surface.
  if (pathname === "/portal" || pathname.startsWith("/portal/")) {
    if (role !== "candidate") {
      const url = req.nextUrl.clone();
      url.pathname = "/login";
      url.searchParams.set("from", pathname);
      return NextResponse.redirect(url);
    }
  }

  return NextResponse.next();
}

/**
 * Only run on the protected surfaces. We list both the bare paths and the
 * `:path*` patterns so /dashboard and /dashboard/anything are both gated
 * (the trailing `:path*` form alone does NOT match the bare path in Next 15).
 * `/`, `/login`, `/api/*`, and Next.js internals are skipped automatically
 * because they don't match.
 */
export const config = {
  matcher: ["/dashboard", "/dashboard/:path*", "/portal", "/portal/:path*"],
};
