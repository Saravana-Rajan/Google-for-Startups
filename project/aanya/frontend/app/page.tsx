/**
 * @fileoverview HireJays public landing page — premium SaaS layout designed
 * to read like Linear / Vercel / Stripe rather than a templated dashboard.
 *
 * Section flow (top to bottom):
 *   1. Sticky nav
 *   2. Dramatic HERO — animated gradient background, big confident headline,
 *      layered live-pipeline mockup with floating event cards on the right,
 *      bigger CTAs with mini-stat trust row beneath.
 *   3. "Built on / Powered by" trust strip — marquee of stack badges.
 *   4. Persona section — three big persona cards (Arjun, Vikram, Ananya)
 *      with the Vikram-bug fix in PersonaCard, plus a quoted testimonial.
 *   5. "How it actually works" — 5 alternating-layout steps with bespoke
 *      product mockups for each.
 *   6. Live recruiter dashboard preview — KPI grid + funnel + activity feed
 *      framed as a browser screenshot.
 *   7. Comparison table — old way vs HireJays way.
 *   8. FAQ accordion (5 items).
 *   9. Big final CTA with founder signature.
 *  10. Multi-column footer.
 *
 * All animations are scroll-driven via framer-motion and respect
 * `prefers-reduced-motion`. Tailwind v4 + design tokens from globals.css.
 */
"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";
import { HMark } from "@/components/h-mark";
import { PersonaCard } from "@/components/persona-card";
import { Sparkline } from "@/components/sparkline";
import { interviewerPersonas } from "@/lib/mock-data";

// Landing-only sections live under components/landing/
import { HeroBackground } from "@/components/landing/hero-background";
import { HeroPipelineMockup } from "@/components/landing/hero-pipeline-mockup";
import { BuiltOnStrip } from "@/components/landing/built-on-strip";
import { HowItWorksSteps } from "@/components/landing/how-it-works-steps";
import { DashboardPreview } from "@/components/landing/dashboard-preview";
import { ComparisonTable } from "@/components/landing/comparison-table";
import { FAQAccordion } from "@/components/landing/faq-accordion";
import { FinalCTA } from "@/components/landing/final-cta";
import { LandingFooter } from "@/components/landing/landing-footer";
import { PersonaTestimonial } from "@/components/landing/persona-testimonial";

// Tiny sparkline data series for the hero stats — illustrative only.
const STAT_SPARK_AGENTS = [3, 5, 6, 8, 10, 12, 13, 14, 15];
const STAT_SPARK_DAYS = [60, 52, 44, 38, 30, 26, 22, 20, 18];
const STAT_SPARK_HANDS_OFF = [40, 55, 62, 70, 76, 82, 86, 89, 92];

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
            <a href="#agents" className="hover:text-foreground transition-colors">
              Interviewers
            </a>
            <a href="#how" className="hover:text-foreground transition-colors">
              How it works
            </a>
            <a href="#faq" className="hover:text-foreground transition-colors">
              FAQ
            </a>
            <a href="#cta" className="hover:text-foreground transition-colors">
              Try the demo
            </a>
          </nav>
          <div className="flex items-center gap-1.5">
            <ThemeToggle />
            <Button
              asChild
              variant="ghost"
              size="sm"
              className="hidden sm:inline-flex h-8"
            >
              <Link href="/portal">Candidate</Link>
            </Button>
            <Button
              asChild
              size="sm"
              className="h-8 gap-1.5 bg-foreground text-background hover:bg-foreground/90"
            >
              <Link href="/dashboard">
                Open dashboard <ArrowRight className="h-3 w-3" />
              </Link>
            </Button>
          </div>
        </div>
      </header>

      {/* ───────── HERO ───────── */}
      <section className="relative overflow-hidden border-b border-border">
        <HeroBackground />

        <div className="container py-14 md:py-20 lg:py-24">
          <div className="grid grid-cols-1 lg:grid-cols-[1.1fr_0.9fr] gap-12 lg:gap-16 items-center">
            {/* Left — copy */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
            >
              {/* Figma-style chip: rounded-full, border, very light shadow, brand-tinted */}
              <span className="inline-flex items-center gap-1.5 rounded-full border border-primary/20 bg-primary/[0.06] px-3 py-1 text-[11px] font-semibold tracking-tight text-primary">
                <Sparkles className="h-3 w-3" />
                Google for Startups AI Agents Challenge
              </span>

              {/* Crisp solid headline — Figma uses heading color #101828 with
                  tightened tracking. The colored word uses brand primary as
                  a flat accent (no gradient — that read AI-generated). */}
              <h1 className="font-display mt-6 text-[44px] md:text-6xl lg:text-[76px] font-bold tracking-[-0.04em] leading-[1.02] text-foreground">
                Hire in <span className="text-primary">18 days</span>,
                <br className="hidden sm:block" /> not 60.
              </h1>

              <p className="mt-6 text-lg md:text-xl text-[hsl(220,9%,46%)] dark:text-foreground/70 leading-[1.55] max-w-xl">
                HireJays is an autonomous team of{" "}
                <span className="font-semibold text-foreground">15 AI agents</span>{" "}
                that source, screen, interview with named personas (Arjun,
                Vikram, Ananya), generate offers, and onboard end-to-end.
                India-first, built on Google ADK + Gemini.
              </p>

              <div className="mt-9 flex flex-col sm:flex-row gap-2.5">
                <Button
                  asChild
                  size="lg"
                  className="group h-11 gap-2 px-5 text-sm font-semibold bg-primary text-primary-foreground hover:bg-[hsl(225,84%,42%)] rounded-[10px] shadow-figma-sm hover:shadow-figma-md transition-all"
                >
                  <Link href="/dashboard">
                    Try the demo
                    <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
                  </Link>
                </Button>
                <Button
                  asChild
                  size="lg"
                  variant="outline"
                  className="h-11 px-5 text-sm font-semibold rounded-[10px] border-border bg-background hover:bg-muted/60 shadow-figma-xs"
                >
                  <Link href="/portal">Candidate portal</Link>
                </Button>
              </div>

              {/* Trust mini-stats — Figma card style: white bg, thin
                  border, almost-zero shadow, no backdrop-blur. */}
              <dl className="mt-12 grid grid-cols-3 gap-3 max-w-lg">
                {[
                  {
                    label: "agents",
                    value: "15",
                    series: STAT_SPARK_AGENTS,
                    trend: "up" as const,
                  },
                  {
                    label: "days-to-hire",
                    value: "18",
                    series: STAT_SPARK_DAYS,
                    trend: "down" as const,
                  },
                  {
                    label: "hands-off",
                    value: "92%",
                    series: STAT_SPARK_HANDS_OFF,
                    trend: "up" as const,
                  },
                ].map((s) => (
                  <div
                    key={s.label}
                    className="rounded-xl border border-border bg-card p-3.5 shadow-figma-xs"
                  >
                    <dt className="text-[10px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
                      {s.label}
                    </dt>
                    <dd className="mt-2 flex items-end justify-between gap-2">
                      <span className="font-display text-[28px] font-bold tracking-[-0.02em] tabular-nums leading-none text-foreground">
                        {s.value}
                      </span>
                      <Sparkline
                        data={s.series}
                        trend={s.trend}
                        width={48}
                        height={24}
                      />
                    </dd>
                  </div>
                ))}
              </dl>
            </motion.div>

            {/* Right — layered live-pipeline mockup */}
            <motion.div
              initial={{ opacity: 0, scale: 0.96, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              transition={{ duration: 0.85, delay: 0.18, ease: [0.22, 1, 0.36, 1] }}
              className="lg:pl-4"
            >
              <HeroPipelineMockup />
            </motion.div>
          </div>
        </div>
      </section>

      {/* ───────── Built on strip ───────── */}
      <BuiltOnStrip />

      {/* ───────── Interviewer personas ───────── */}
      <section id="agents" className="border-b border-border bg-background">
        <div className="container py-14 md:py-20">
          <div className="mx-auto max-w-2xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted/60 px-2.5 py-1 text-[11px] font-semibold tracking-tight text-muted-foreground">
              Meet your interviewers
            </span>
            <h2 className="font-display mt-5 text-[36px] md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground">
              Three named personas.<br className="hidden sm:block" />
              <span className="text-muted-foreground">One consistent rubric.</span>
            </h2>
            <p className="mt-5 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-xl mx-auto">
              Candidates actually remember our interviewers — they have names,
              voices, and personalities. No more &ldquo;AI bot #4&rdquo;.
            </p>
          </div>

          <div className="mt-14 grid grid-cols-1 md:grid-cols-3 gap-5">
            {interviewerPersonas.map((p, i) => (
              <PersonaCard key={p.id} persona={p} index={i} />
            ))}
          </div>

          <PersonaTestimonial />
        </div>
      </section>

      {/* ───────── How it works (5 steps) ───────── */}
      <HowItWorksSteps />

      {/* ───────── Live dashboard preview ───────── */}
      <DashboardPreview />

      {/* ───────── Comparison table ───────── */}
      <ComparisonTable />

      {/* ───────── FAQ ───────── */}
      <FAQAccordion />

      {/* ───────── Final CTA ───────── */}
      <FinalCTA />

      {/* ───────── Footer ───────── */}
      <LandingFooter />
    </div>
  );
}
