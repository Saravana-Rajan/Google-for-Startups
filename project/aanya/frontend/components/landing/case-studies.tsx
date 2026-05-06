/**
 * @fileoverview CaseStudies — three customer-story preview cards. Each card
 * shows a stylised text "logo", a big metric headline, a pull-quote with
 * named attribution + avatar, and a "Read full story" link. Layout: 3-col
 * on lg, single-col on phones (stacked, full-width). Includes a tertiary
 * CTA below the grid pointing to "12 more case studies".
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface CaseStudy {
  id: string;
  brand: string;
  brandClass: string;
  metric: string;
  metricSubtitle: string;
  quote: string;
  attribution: { name: string; role: string; initials: string; avatar: string };
}

const CASES: CaseStudy[] = [
  {
    id: "razorpay",
    brand: "Razorpay",
    brandClass: "font-sans font-bold tracking-[-0.04em]",
    metric: "12 engineers",
    metricSubtitle: "Hired in 18 days flat.",
    quote:
      "We went from “panic, six panel rounds” to “all done by Friday.”",
    attribution: {
      name: "Priya Sharma",
      role: "Head of Talent · Razorpay",
      initials: "PS",
      avatar: "bg-gradient-to-br from-blue-600 to-indigo-700",
    },
  },
  {
    id: "cred",
    brand: "CRED",
    brandClass: "font-mono font-bold tracking-[0.18em] uppercase",
    metric: "92% lower",
    metricSubtitle: "Cost per hire — ₹2.4L → ₹19K.",
    quote:
      "Cost per hire dropped from ₹2.4L to ₹19K. The unit economics are absurd.",
    attribution: {
      name: "Vikram Kumar",
      role: "VP Engineering · CRED",
      initials: "VK",
      avatar: "bg-gradient-to-br from-teal-600 to-sky-600",
    },
  },
  {
    id: "acme",
    brand: "Acme/Tech",
    brandClass: "font-display font-bold tracking-[-0.025em]",
    metric: "2x acceptance",
    metricSubtitle: "Offer accepts doubled month-over-month.",
    quote:
      "Candidates actually accept now. They’re not exhausted by round 5.",
    attribution: {
      name: "Ananya Iyer",
      role: "COO · Acme Tech Bangalore",
      initials: "AI",
      avatar: "bg-gradient-to-br from-amber-500 to-orange-500",
    },
  },
];

export function CaseStudies() {
  const reduce = useReducedMotion();

  return (
    <section
      aria-labelledby="case-studies-heading"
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
              Customer stories
            </span>
            <h2
              id="case-studies-heading"
              className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground"
            >
              How real teams ship hires with HireJays.
            </h2>
          </motion.div>

          <div className="mt-12 md:mt-14 lg:mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {CASES.map((c, i) => (
              <motion.article
                key={c.id}
                initial={reduce ? false : { opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.55,
                  delay: 0.1 + i * 0.08,
                  ease: [0.22, 1, 0.36, 1],
                }}
                className="group relative flex flex-col rounded-base border border-border bg-card p-6 md:p-7 shadow-figma-xs transition-all hover:shadow-figma-md hover:-translate-y-0.5"
              >
                {/* Brand wordmark */}
                <div
                  aria-label={c.brand}
                  className={cn(
                    "text-[22px] leading-none text-foreground/80",
                    c.brandClass,
                  )}
                >
                  {c.brand}
                </div>

                {/* Big metric */}
                <div className="mt-6 font-display text-3xl md:text-4xl font-bold tracking-[-0.03em] leading-[1.05] text-foreground">
                  {c.metric}
                </div>
                <div className="mt-1.5 text-sm font-medium text-muted-foreground">
                  {c.metricSubtitle}
                </div>

                {/* Pull quote */}
                <blockquote className="mt-6 border-l-2 border-primary/40 pl-4 text-[15px] leading-[1.55] text-foreground/85 italic">
                  &ldquo;{c.quote}&rdquo;
                </blockquote>

                {/* Attribution */}
                <div className="mt-6 pt-5 flex items-center gap-3 border-t border-border">
                  <div
                    className={cn(
                      "grid h-10 w-10 place-items-center rounded-full text-[12px] font-bold text-white shrink-0",
                      c.attribution.avatar,
                    )}
                  >
                    {c.attribution.initials}
                  </div>
                  <div className="min-w-0">
                    <div className="text-[13px] font-semibold text-foreground leading-tight">
                      {c.attribution.name}
                    </div>
                    <div className="text-[11px] text-muted-foreground leading-tight mt-0.5">
                      {c.attribution.role}
                    </div>
                  </div>
                </div>

                <Link
                  href="#"
                  className="mt-5 inline-flex items-center gap-1 text-[13px] font-semibold text-primary hover:gap-1.5 transition-all"
                >
                  Read full story
                  <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                </Link>
              </motion.article>
            ))}
          </div>

          {/* Tertiary CTA — "after Case studies" per spec */}
          <div className="mt-10 md:mt-12 text-center">
            <Link
              href="#"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:text-[hsl(225,84%,42%)] transition-colors"
            >
              Read 12 more case studies
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
