/**
 * @fileoverview HireJays public landing page — premium-SaaS visual style:
 * split hero with a live animated funnel diagram, three named persona cards
 * for the AI interviewers (Arjun, Vikram, Ananya), a horizontal stage
 * timeline of the 8-stage hiring journey, a "built on" trust strip, and a
 * single confident CTA.
 */
"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Github,
  Sparkles,
  ShieldCheck,
  Zap,
  IndianRupee,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";
import { HMark } from "@/components/h-mark";
import { HeroFunnelDiagram } from "@/components/hero-funnel-diagram";
import { PersonaCard } from "@/components/persona-card";
import { StageTimeline } from "@/components/stage-timeline";
import { interviewerPersonas } from "@/lib/mock-data";

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-background">
      {/* Top nav */}
      <header className="sticky top-0 z-40 border-b border-border/60 bg-background/75 backdrop-blur-xl">
        <div className="container flex h-14 items-center justify-between">
          <Link href="/" className="flex items-center gap-2 font-semibold" aria-label="HireJays home">
            <HMark size={26} />
            <span className="font-display text-base font-bold tracking-tight">
              HireJays
            </span>
            <span className="ml-1 hidden sm:inline rounded-md border border-border/70 bg-muted/60 px-1.5 py-0.5 text-[10px] font-mono text-muted-foreground">
              demo
            </span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-xs font-medium text-muted-foreground">
            <a href="#agents" className="hover:text-foreground transition-colors">Interviewers</a>
            <a href="#how" className="hover:text-foreground transition-colors">How it works</a>
            <a href="#cta" className="hover:text-foreground transition-colors">Try the demo</a>
          </nav>
          <div className="flex items-center gap-1.5">
            <ThemeToggle />
            <Button asChild variant="ghost" size="sm" className="hidden sm:inline-flex h-8">
              <Link href="/portal">Candidate</Link>
            </Button>
            <Button asChild size="sm" className="h-8 gap-1.5 bg-foreground text-background hover:bg-foreground/90">
              <Link href="/dashboard">
                Open dashboard <ArrowRight className="h-3 w-3" />
              </Link>
            </Button>
          </div>
        </div>
      </header>

      {/* HERO */}
      <section className="relative overflow-hidden border-b border-border/60">
        {/* Background flourishes */}
        <div aria-hidden className="absolute inset-0 -z-10 bg-grid opacity-[0.35] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_30%,black,transparent)]" />
        <div aria-hidden className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_50%_40%_at_70%_20%,hsl(var(--primary)/0.18),transparent_70%)]" />
        <div aria-hidden className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_40%_30%_at_15%_60%,hsl(var(--accent)/0.12),transparent_70%)]" />

        <div className="container py-16 md:py-24">
          <div className="grid grid-cols-1 lg:grid-cols-[1.05fr_0.95fr] gap-12 lg:gap-16 items-center">
            {/* Left: copy */}
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            >
              <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card/60 px-3 py-1 text-[11px] font-medium text-muted-foreground backdrop-blur">
                <Sparkles className="h-3 w-3 text-primary" />
                Built for the Google for Startups AI Agents Challenge
              </span>

              <h1 className="font-display mt-6 text-5xl md:text-6xl lg:text-7xl font-bold tracking-tightest leading-[1.02]">
                Hire in{" "}
                <span className="text-brand-gradient">18 days</span>,
                <br className="hidden sm:block" /> not 60.
              </h1>

              <p className="mt-6 text-lg md:text-xl text-foreground/70 leading-relaxed max-w-xl">
                HireJays is an autonomous team of 15 AI agents — they source, screen,{" "}
                <span className="font-medium text-foreground">interview with named personas</span>
                {" "}(Arjun, Vikram, Ananya), generate offers, and onboard your hires
                end-to-end. India-first, built on Google ADK + Gemini.
              </p>

              <div className="mt-10 flex flex-col sm:flex-row gap-3">
                <Button
                  asChild
                  size="lg"
                  className="h-11 gap-2 bg-foreground text-background hover:bg-foreground/90 hover:shadow-glow transition-all"
                >
                  <Link href="/dashboard">
                    Try the demo
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button asChild size="lg" variant="outline" className="h-11">
                  <Link href="/portal">Candidate portal</Link>
                </Button>
              </div>

              {/* Trust mini-stats */}
              <dl className="mt-10 grid grid-cols-3 gap-4 max-w-md">
                {[
                  { label: "agents in concert", value: "15" },
                  { label: "avg days-to-hire", value: "18" },
                  { label: "hands-off rate", value: "92%" },
                ].map((s) => (
                  <div key={s.label} className="border-l-2 border-border/70 pl-3">
                    <dt className="text-[10px] uppercase tracking-wider font-medium text-muted-foreground">
                      {s.label}
                    </dt>
                    <dd className="font-display text-2xl font-bold tracking-tight tabular-nums mt-0.5">
                      {s.value}
                    </dd>
                  </div>
                ))}
              </dl>
            </motion.div>

            {/* Right: live diagram */}
            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.7, delay: 0.15, ease: [0.22, 1, 0.36, 1] }}
              className="lg:pl-6"
            >
              <HeroFunnelDiagram />
            </motion.div>
          </div>
        </div>
      </section>

      {/* INTERVIEWER PERSONAS */}
      <section id="agents" className="border-b border-border/60">
        <div className="container py-20 md:py-28">
          <div className="max-w-2xl">
            <span className="text-[11px] uppercase tracking-wider font-semibold text-primary">
              Meet your interviewers
            </span>
            <h2 className="font-display mt-3 text-4xl md:text-5xl font-bold tracking-tightest leading-[1.05]">
              Three named personas. <br className="hidden sm:block" />
              <span className="text-foreground/55">One consistent rubric.</span>
            </h2>
            <p className="mt-5 text-base text-foreground/70 leading-relaxed">
              Candidates actually remember our interviewers — because they have
              names, voices, and personalities. No more "AI bot #4."
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 md:grid-cols-3 gap-5">
            {interviewerPersonas.map((p, i) => (
              <PersonaCard key={p.id} persona={p} index={i} />
            ))}
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section id="how" className="border-b border-border/60 bg-muted/40">
        <div className="container py-20 md:py-28">
          <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-6 mb-12">
            <div className="max-w-2xl">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-primary">
                The journey
              </span>
              <h2 className="font-display mt-3 text-4xl md:text-5xl font-bold tracking-tightest leading-[1.05]">
                Eight stages. Zero spreadsheets.
              </h2>
            </div>
            <p className="max-w-md text-sm text-muted-foreground leading-relaxed">
              Each stage is owned by a specialised agent. Hand-offs are clean,
              there's a paper trail at every step, and a human is escalated to
              only on edge cases.
            </p>
          </div>
          <StageTimeline />
        </div>
      </section>

      {/* TRUST STRIP */}
      <section className="border-b border-border/60">
        <div className="container py-12">
          <div className="flex flex-col md:flex-row items-center justify-between gap-6">
            <div>
              <div className="text-[10px] uppercase tracking-wider font-semibold text-muted-foreground">
                Built on
              </div>
              <div className="mt-2 font-display text-lg font-semibold">
                Google ADK · Gemini · Cloud Run
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
              {[
                { Icon: ShieldCheck, label: "PCI-DSS aware" },
                { Icon: Zap, label: "Sub-second routing" },
                { Icon: IndianRupee, label: "INR-native comp models" },
              ].map((b) => (
                <span
                  key={b.label}
                  className="inline-flex items-center gap-1.5 rounded-full border border-border/70 bg-card px-3 py-1.5"
                >
                  <b.Icon className="h-3 w-3 text-primary" />
                  {b.label}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section id="cta" className="relative overflow-hidden border-b border-border/60">
        <div aria-hidden className="absolute inset-0 -z-10 bg-[radial-gradient(60%_60%_at_50%_50%,hsl(var(--primary)/0.12),transparent_70%)]" />
        <div className="container py-20 md:py-28 text-center max-w-3xl mx-auto">
          <h2 className="font-display text-4xl md:text-5xl font-bold tracking-tightest leading-[1.05]">
            Stop reading resumes.{" "}
            <span className="text-brand-gradient">Start meeting hires.</span>
          </h2>
          <p className="mt-5 text-base md:text-lg text-foreground/70 leading-relaxed">
            Open the recruiter dashboard or step into the candidate portal — the
            full demo runs against live mock data so you can poke at every screen.
          </p>
          <div className="mt-9 flex flex-col sm:flex-row gap-3 justify-center">
            <Button
              asChild
              size="lg"
              className="h-12 gap-2 bg-foreground text-background hover:bg-foreground/90 hover:shadow-glow"
            >
              <Link href="/dashboard">
                Try the demo
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline" className="h-12 gap-2">
              <a href="https://github.com" target="_blank" rel="noreferrer noopener">
                <Github className="h-4 w-4" />
                View on GitHub
              </a>
            </Button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-10">
        <div className="container flex flex-col md:flex-row items-center justify-between gap-3 text-xs text-muted-foreground">
          <div className="flex items-center gap-2">
            <HMark size={20} />
            <span>HireJays · made for the Google for Startups AI Agents Challenge</span>
          </div>
          <div className="flex items-center gap-4">
            <a href="https://github.com" className="hover:text-foreground transition-colors inline-flex items-center gap-1.5">
              <Github className="h-3 w-3" /> GitHub
            </a>
            <span>· 2026</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
