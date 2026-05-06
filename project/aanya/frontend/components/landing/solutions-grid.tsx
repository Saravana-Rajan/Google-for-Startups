/**
 * @fileoverview SolutionsGrid — HireVue-style 4-card feature matrix mapping
 * to the four agent funnel stages: Source / Assess / Interview / Decide. Each
 * card has a brand-tinted icon chip, a punchy lead, a description and three
 * bullet proof-points. 4-column on lg, 2x2 on md, single column on phones.
 * Uses Figma tokens — rounded-base, hairline border, shadow-figma-xs.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import {
  Search,
  ClipboardCheck,
  MessageSquare,
  FileText,
  ArrowRight,
  Check,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface Solution {
  id: "source" | "assess" | "interview" | "decide";
  Icon: React.ElementType;
  /** Stage label that hovers above the title. */
  stage: string;
  title: string;
  description: string;
  bullets: string[];
  href: string;
  /** Tailwind class for the icon chip surface. */
  chip: string;
}

const SOLUTIONS: Solution[] = [
  {
    id: "source",
    Icon: Search,
    stage: "01 · Source",
    title: "Find every qualified candidate, automatically.",
    description:
      "Scrapes LinkedIn, Naukri, GitHub and inbound email in parallel, deduplicates aggressively, and scores each profile against the refined JD.",
    bullets: [
      "47 candidates in 12 minutes",
      "Indian + global talent pools",
      "Zero recruiter time",
    ],
    href: "/dashboard",
    chip: "bg-blue-50 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300",
  },
  {
    id: "assess",
    Icon: ClipboardCheck,
    stage: "02 · Assess",
    title: "Test skills, not buzzwords.",
    description:
      "AI-generated MCQ + coding tests for every role, with real-time cheat detection on webcam, microphone and tab-focus signals.",
    bullets: [
      "Per-role question generation by Gemini",
      "Live webcam + tab-switch monitoring",
      "Auto-grade in 90 seconds",
    ],
    href: "/dashboard",
    chip: "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300",
  },
  {
    id: "interview",
    Icon: MessageSquare,
    stage: "03 · Interview",
    title: "Three named AI interviewers. One consistent rubric.",
    description:
      "Arjun, Vikram and Ananya conduct video interviews with HeyGen avatars — same rubric every time, no panel-fatigue drift.",
    bullets: [
      "Hindi + English support",
      "Reads facial expressions",
      "Auto-transcribed",
    ],
    href: "/dashboard",
    chip: "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300",
  },
  {
    id: "decide",
    Icon: FileText,
    stage: "04 · Decide",
    title: "Offer letters drafted in seconds.",
    description:
      "Generates personalised offer PDFs, reserves Day-1 assets, and runs document KYC end-to-end before the candidate even signs.",
    bullets: [
      "Aadhar + PAN auto-verified by Gemini",
      "Atomic asset inventory",
      "Day-1 onboarding email",
    ],
    href: "/dashboard",
    chip: "bg-primary/10 text-primary",
  },
];

export function SolutionsGrid() {
  const reduce = useReducedMotion();

  return (
    <section
      id="solutions"
      aria-labelledby="solutions-heading"
      className="relative border-b border-border bg-muted/40 dark:bg-muted/20"
    >
      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <motion.div
            initial={reduce ? false : { opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            className="mx-auto max-w-2xl text-center"
          >
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-background px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground shadow-figma-xs">
              What HireJays does
            </span>
            <h2
              id="solutions-heading"
              className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground"
            >
              Four agents that replace your entire hiring funnel.
            </h2>
            <p className="mt-5 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-xl mx-auto">
              Source, assess, interview and decide — one platform, one rubric,
              one source of truth for every hire.
            </p>
          </motion.div>

          <div className="mt-12 md:mt-14 lg:mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-5">
            {SOLUTIONS.map((s, i) => (
              <motion.article
                key={s.id}
                initial={reduce ? false : { opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.5,
                  delay: 0.1 + i * 0.06,
                  ease: [0.22, 1, 0.36, 1],
                }}
                className="group relative flex flex-col rounded-base border border-border bg-card p-5 md:p-6 shadow-figma-xs transition-all hover:shadow-figma-md hover:border-border/80"
              >
                <div className="flex items-center justify-between">
                  <span
                    className={cn(
                      "grid h-10 w-10 place-items-center rounded-lg",
                      s.chip,
                    )}
                  >
                    <s.Icon className="h-5 w-5" strokeWidth={2} />
                  </span>
                  <span className="text-[10px] uppercase tracking-[0.1em] font-semibold text-muted-foreground tabular-nums">
                    {s.stage}
                  </span>
                </div>

                <h3 className="font-display mt-5 text-lg md:text-xl font-bold tracking-[-0.02em] leading-[1.2] text-foreground">
                  {s.title}
                </h3>
                <p className="mt-2.5 text-sm leading-[1.55] text-muted-foreground">
                  {s.description}
                </p>

                <ul className="mt-5 space-y-2 border-t border-border pt-4">
                  {s.bullets.map((b) => (
                    <li key={b} className="flex items-start gap-2 text-[13px] leading-[1.45] text-foreground/85">
                      <span className="mt-0.5 grid h-4 w-4 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
                        <Check className="h-2.5 w-2.5" strokeWidth={3} />
                      </span>
                      <span>{b}</span>
                    </li>
                  ))}
                </ul>

                <Link
                  href={s.href}
                  className="mt-6 inline-flex items-center gap-1 text-[13px] font-semibold text-primary hover:gap-1.5 transition-all"
                >
                  Learn more
                  <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                </Link>
              </motion.article>
            ))}
          </div>

          {/* Secondary CTA — sprinkled per spec ("after Solutions") */}
          <div className="mt-10 md:mt-12 flex justify-center">
            <Button
              asChild
              size="lg"
              variant="outline"
              className="h-11 gap-2 px-5 text-sm font-semibold rounded-[10px] border-border bg-background hover:bg-muted/60 shadow-figma-xs"
            >
              <Link href="/dashboard">
                Try the recruiter dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}
