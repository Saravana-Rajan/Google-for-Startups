/**
 * @fileoverview /login — premium centered-card mock auth page.
 *
 * No real password check. The two role buttons each call signIn(role, email),
 * which writes the cookies the middleware needs and hard-redirects to the
 * appropriate surface. Email + password fields are present so the page reads
 * like a real product, but they are intentionally non-validating to keep the
 * demo friction-free.
 *
 * Visual: matches the Figma design system — brand #1447e6, Inter, rounded-base
 * (12px), shadow-figma-xs on the card surface, soft brand-tinted gradient
 * backdrop. Dark-mode parity via existing semantic tokens.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, Loader2, Lock, Mail } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { HMark } from "@/components/h-mark";
import { signIn, type UserRole } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [pending, setPending] = React.useState<UserRole | null>(null);

  const handleSignIn = (role: UserRole) => {
    // We intentionally skip empty-email validation — the spec says any
    // email/password works. If the field is blank, fall back to a sensible
    // demo identity so the sidebar greeting still reads naturally.
    const finalEmail =
      email.trim() ||
      (role === "recruiter" ? "ravi.menon@hirejays.com" : "karthik.iyer@gmail.com");
    setPending(role);
    // signIn() does the cookie write + window.location redirect itself.
    signIn(role, finalEmail);
    // Belt-and-braces: if window.location is somehow blocked, nudge via
    // the Next router after a short pause.
    setTimeout(() => {
      if (role === "recruiter") router.replace("/dashboard");
      else router.replace("/portal");
    }, 600);
  };

  return (
    <div className="relative min-h-screen flex items-center justify-center px-4 py-12 bg-background overflow-hidden">
      {/* Backdrop — soft brand glow + dotted texture. Decorative only. */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(20,71,230,0.08),_transparent_60%),radial-gradient(ellipse_at_bottom,_rgba(254,154,0,0.05),_transparent_55%)]"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 opacity-[0.04] [background-image:radial-gradient(circle_at_1px_1px,_currentColor_1px,_transparent_0)] [background-size:24px_24px] text-foreground"
      />

      <div className="relative w-full max-w-md">
        {/* Top brand row */}
        <div className="flex flex-col items-center gap-3 mb-8">
          <Link
            href="/"
            className="flex items-center gap-2"
            aria-label="HireJays home"
          >
            <HMark size={36} glow />
            <span className="font-display text-lg font-bold tracking-tight">
              HireJays
            </span>
          </Link>
        </div>

        {/* Card */}
        <div className="rounded-base border border-[var(--color-border-default)] bg-card shadow-xs p-7 md:p-8">
          <div className="text-center">
            <h1 className="font-display text-2xl font-bold tracking-tight text-heading">
              Welcome back
            </h1>
            <p className="mt-1.5 text-sm text-body">
              Sign in to your HireJays workspace
            </p>
          </div>

          <form
            className="mt-7 space-y-4"
            onSubmit={(e) => {
              // Default the form submission to the recruiter sign-in so
              // pressing Enter in either input does something sensible.
              e.preventDefault();
              handleSignIn("recruiter");
            }}
          >
            <div className="space-y-1.5">
              <Label htmlFor="login-email">Email</Label>
              <div className="relative">
                <Mail
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-body-subtle"
                  aria-hidden
                />
                <Input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@company.com"
                  className="pl-9"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={pending !== null}
                />
              </div>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="login-password">Password</Label>
              <div className="relative">
                <Lock
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-body-subtle"
                  aria-hidden
                />
                <Input
                  id="login-password"
                  type="password"
                  autoComplete="current-password"
                  placeholder="********"
                  className="pl-9"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={pending !== null}
                />
              </div>
            </div>

            <div className="flex flex-col gap-2 pt-2">
              <Button
                type="button"
                size="lg"
                className="w-full gap-2"
                onClick={() => handleSignIn("recruiter")}
                disabled={pending !== null}
              >
                {pending === "recruiter" ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Signing in…
                  </>
                ) : (
                  <>
                    Sign in as Recruiter
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </Button>
              <Button
                type="button"
                variant="outline"
                size="lg"
                className="w-full gap-2"
                onClick={() => handleSignIn("candidate")}
                disabled={pending !== null}
              >
                {pending === "candidate" ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Signing in…
                  </>
                ) : (
                  <>
                    Continue as Candidate
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </Button>
            </div>
          </form>

          {/* Demo helper */}
          <div
            className="mt-6 rounded-base border border-[var(--color-border-default)] bg-[var(--color-bg-neutral-tertiary)] px-3.5 py-2.5 text-xs text-body"
            role="note"
          >
            <span className="font-semibold text-heading">Demo:</span> any
            email/password works. Pick your role above.
          </div>
        </div>

        {/* Back to home */}
        <div className="mt-6 text-center">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-body-subtle hover:text-heading transition-colors"
          >
            <ArrowLeft className="h-3 w-3" /> Back to home
          </Link>
        </div>
      </div>
    </div>
  );
}
