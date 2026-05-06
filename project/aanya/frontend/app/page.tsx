/**
 * @fileoverview HireJays public landing page — rebuilt in the HireVue
 * enterprise-B2B style. Heavier on social proof (logo wall, big stats band,
 * case studies, resource library) and lighter on the playful framer-motion
 * loops that read as "AI demo template".
 *
 * Section flow (top → bottom):
 *   1. Sticky nav
 *   2. HERO — eyebrow chip, big H1, 2 CTAs, trust line, 4 inline mini-stats,
 *      smaller live pipeline mockup on the right
 *   3. Customer logo wall (10 stylised wordmarks)
 *   4. Solutions grid (Source · Assess · Interview · Decide)
 *   5. Big stats band (always-dark)
 *   6. Industry verticals (Tech · IT Services · SaaS · Consulting)
 *   7. Persona section (Arjun · Vikram · Ananya) — kept from prior version
 *   8. Live recruiter dashboard preview
 *   9. Case studies (Razorpay · CRED · Acme Tech)
 *  10. Resource library preview
 *  11. CTA band — "Get a demo" with form
 *  12. FAQ accordion
 *  13. Final CTA + Footer (kept)
 *
 * Multiple "Get a demo" CTAs are sprinkled throughout to mirror HireVue's
 * pacing. Animations are single-fire fade-in on mount (not whileInView)
 * and respect prefers-reduced-motion.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, PlayCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";
import { HMark } from "@/components/h-mark";
import { PersonaCard } from "@/components/persona-card";
import { interviewerPersonas } from "@/lib/mock-data";
import { getCurrentUserClient, type AuthUser } from "@/lib/auth";

// Landing-only sections live under components/landing/
import { HeroBackground } from "@/components/landing/hero-background";
import { HeroPipelineMockup } from "@/components/landing/hero-pipeline-mockup";
import { CustomerLogoWall } from "@/components/landing/customer-logo-wall";
import { SolutionsGrid } from "@/components/landing/solutions-grid";
import { BigStatsBand } from "@/components/landing/big-stats-band";
import { IndustryVerticals } from "@/components/landing/industry-verticals";
import { DashboardPreview } from "@/components/landing/dashboard-preview";
import { CaseStudies } from "@/components/landing/case-studies";
import { ResourcesPreview } from "@/components/landing/resources-preview";
import { CTABand } from "@/components/landing/cta-band";
import { FAQAccordion } from "@/components/landing/faq-accordion";
import { FinalCTA } from "@/components/landing/final-cta";
import { LandingFooter } from "@/components/landing/landing-footer";

// Hero mini-stats — shown inline beneath the CTA row.
const HERO_MINI_STATS = [
  { value: "18d", label: "avg time-to-hire" },
  { value: "₹1.85L", label: "saved per hire" },
  { value: "0", label: "HR humans needed" },
  { value: "97%", label: "candidate satisfaction" },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-background overflow-x-hidden">
      {/* ───────── Top nav ───────── */}
      <header className="sticky top-0 z-40 border-b border-border/60 bg-background/70 backdrop-blur-xl">
        <div className="container flex h-14 items-center justify-between">
          <Link
            href="/"
            className="flex items-center gap-2 font-semibold"
            aria-label="HireJays home"
          >
            <HMark size={26} />
            <span className="font-display text-base font-bold tracking-tight">
              HireJays
            </span>
            <span className="ml-1 hidden sm:inline rounded-md border border-border/70 bg-muted/60 px-1.5 py-0.5 text-[10px] font-mono text-muted-foreground">
              demo
            </span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-xs font-medium text-muted-foreground">
            <a href="#solutions" className="hover:text-foreground transition-colors">
              Solutions
            </a>
            <a href="#agents" className="hover:text-foreground transition-colors">
              Interviewers
            </a>
            <a href="#get-demo" className="hover:text-foreground transition-colors">
              Customers
            </a>
            <a href="#faq" className="hover:text-foreground transition-colors">
              FAQ
            </a>
          </nav>
          <div className="flex items-center gap-1.5">
            <ThemeToggle />
            <HeaderAuthCTA />
          </div>
        </div>
      </header>

      <main>
        {/* ───────── 1. HERO ───────── */}
        <section className="relative overflow-hidden border-b border-border">
          <HeroBackground />

          <div className="container py-16 md:py-20 lg:py-24">
            <div className="mx-auto max-w-7xl">
              <div className="grid grid-cols-1 lg:grid-cols-[6fr_4fr] gap-12 lg:gap-14 items-center">
                {/* LEFT — copy (60%) */}
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
                >
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-primary/20 bg-primary/[0.06] px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.08em] text-primary">
                    Enterprise AI hiring · India
                  </span>

                  <h1 className="font-display mt-5 text-5xl sm:text-6xl md:text-[68px] lg:text-[76px] xl:text-[84px] font-bold tracking-[-0.04em] leading-[0.98] text-foreground">
                    Hire 5x faster.
                    <br className="hidden sm:block" />
                    With AI agents,
                    <br className="hidden sm:block" />{" "}
                    <span className="text-primary">not AI guesses.</span>
                  </h1>

                  <p className="mt-6 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-xl">
                    HireJays is an enterprise-grade AI hiring platform: 15
                    autonomous agents source, screen, interview, and onboard
                    end-to-end. India-first, built on Google ADK + Gemini.
                  </p>

                  <div className="mt-8 flex flex-col sm:flex-row gap-3">
                    <Button
                      asChild
                      size="lg"
                      className="group h-11 gap-2 px-5 text-sm font-semibold bg-primary text-primary-foreground hover:bg-[hsl(225,84%,42%)] rounded-[10px] shadow-figma-sm hover:shadow-figma-md transition-all"
                    >
                      <Link href="#get-demo">
                        Get a demo
                        <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
                      </Link>
                    </Button>
                    <Button
                      asChild
                      size="lg"
                      variant="outline"
                      className="h-11 gap-2 px-5 text-sm font-semibold rounded-[10px] border-border bg-background hover:bg-muted/60 shadow-figma-xs"
                    >
                      <a href="#agents">
                        <PlayCircle className="h-4 w-4" />
                        Watch 90s video
                      </a>
                    </Button>
                  </div>

                  {/* Trust line */}
                  <p className="mt-6 text-[12px] text-muted-foreground">
                    Trusted by{" "}
                    <span className="font-semibold text-foreground">
                      Razorpay, Zerodha, Flipkart, CRED, Acme Tech
                    </span>{" "}
                    +12 more
                  </p>
                </motion.div>

                {/* RIGHT — pipeline mockup (40%) */}
                <motion.div
                  initial={{ opacity: 0, scale: 0.96, y: 20 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  transition={{ duration: 0.85, delay: 0.18, ease: [0.22, 1, 0.36, 1] }}
                  className="hidden md:block lg:pl-2"
                >
                  <HeroPipelineMockup />
                </motion.div>
              </div>

              {/* Inline mini-stats — 4 across the bottom */}
              <motion.ul
                role="list"
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.4, ease: [0.22, 1, 0.36, 1] }}
                className="mt-14 md:mt-16 lg:mt-20 grid grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-8 border-t border-border pt-8 md:pt-10"
              >
                {HERO_MINI_STATS.map((s) => (
                  <li key={s.label} className="text-left">
                    <div
                      className="font-display text-3xl md:text-4xl font-bold tracking-[-0.03em] tabular-nums leading-none text-foreground"
                      aria-label={`${s.value} ${s.label}`}
                    >
                      {s.value}
                    </div>
                    <div className="mt-2 text-[12px] md:text-[13px] text-muted-foreground leading-snug">
                      {s.label}
                    </div>
                  </li>
                ))}
              </motion.ul>
            </div>
          </div>
        </section>

        {/* ───────── 2. Logo wall ───────── */}
        <CustomerLogoWall />

        {/* ───────── 3. Solutions grid (4 agent cards) ───────── */}
        <SolutionsGrid />

        {/* ───────── 4. Big stats band (always dark) ───────── */}
        <BigStatsBand />

        {/* ───────── 5. Industry verticals ───────── */}
        <IndustryVerticals />

        {/* ───────── 6. Interviewer personas (kept from prior version) ───────── */}
        <section id="agents" className="border-b border-border bg-muted/40 dark:bg-muted/20">
          <div className="container py-16 md:py-20 lg:py-24">
            <div className="mx-auto max-w-7xl">
              <div className="mx-auto max-w-2xl text-center">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-background px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground shadow-figma-xs">
                  Meet your AI interviewers
                </span>
                <h2 className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground">
                  Three named personas.
                  <br className="hidden sm:block" />
                  <span className="text-muted-foreground">One consistent rubric.</span>
                </h2>
                <p className="mt-5 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-xl mx-auto">
                  Candidates actually remember our interviewers — they have names,
                  voices, and personalities. No more &ldquo;AI bot #4&rdquo;.
                </p>
              </div>

              <div className="mt-12 md:mt-14 lg:mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {interviewerPersonas.map((p, i) => (
                  <PersonaCard key={p.id} persona={p} index={i} />
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* ───────── 7. Live dashboard preview ───────── */}
        <DashboardPreview />

        {/* ───────── 8. Case studies ───────── */}
        <CaseStudies />

        {/* ───────── 9. Resource library preview ───────── */}
        <ResourcesPreview />

        {/* ───────── 10. CTA band (Get a demo form) ───────── */}
        <CTABand />

        {/* ───────── 11. FAQ ───────── */}
        <FAQAccordion />

        {/* ───────── 12. Final CTA (kept) ───────── */}
        <FinalCTA />
      </main>

      {/* ───────── Footer (kept) ───────── */}
      <LandingFooter />
    </div>
  );
}

/**
 * Header CTA — chooses what to render based on the auth cookie:
 *   - anonymous: "Get a demo" CTA → #get-demo (anchor on the page)
 *   - recruiter: "Open dashboard" → /dashboard
 *   - candidate: "My application" → /portal
 *
 * Renders an empty shell on first paint to avoid a flash of the wrong CTA
 * for already-signed-in users on hard refresh.
 */
function HeaderAuthCTA() {
  const [user, setUser] = React.useState<AuthUser | null>(null);
  const [mounted, setMounted] = React.useState(false);

  React.useEffect(() => {
    setMounted(true);
    setUser(getCurrentUserClient());
  }, []);

  if (!mounted) {
    return (
      <div
        aria-hidden
        className="h-8 w-[120px] rounded-md bg-muted/40 animate-pulse"
      />
    );
  }

  if (user?.role === "recruiter") {
    return (
      <Button
        asChild
        size="sm"
        className="h-8 gap-1.5 bg-foreground text-background hover:bg-foreground/90"
      >
        <Link href="/dashboard">
          Open dashboard <ArrowRight className="h-3 w-3" />
        </Link>
      </Button>
    );
  }

  if (user?.role === "candidate") {
    return (
      <Button
        asChild
        size="sm"
        className="h-8 gap-1.5 bg-foreground text-background hover:bg-foreground/90"
      >
        <Link href="/portal">
          My application <ArrowRight className="h-3 w-3" />
        </Link>
      </Button>
    );
  }

  return (
    <Button
      asChild
      size="sm"
      className="h-8 gap-1.5 bg-primary text-primary-foreground hover:bg-[hsl(225,84%,42%)]"
    >
      <Link href="#get-demo">
        Get a demo <ArrowRight className="h-3 w-3" />
      </Link>
    </Button>
  );
}
