/**
 * @fileoverview "Old way vs HireJays way" comparison. Two columns rendered as
 * stacked rows on mobile, side-by-side on lg+. Left column muted/gray with X
 * icons; right column branded blue with checkmark icons. Each row reveals on
 * scroll with a small horizontal slide.
 */
"use client";

import { motion, useReducedMotion } from "framer-motion";
import { Check, X } from "lucide-react";
import { cn } from "@/lib/utils";

interface Row {
  oldWay: string;
  newWay: string;
}

const ROWS: Row[] = [
  { oldWay: "30–45 days to hire", newWay: "4 hours to first interview" },
  { oldWay: "₹2,00,000 cost per hire", newWay: "Under ₹500 in compute" },
  { oldWay: "3 HR + 4 interviewers", newWay: "0 humans in the loop" },
  { oldWay: "Inconsistent rubrics across panels", newWay: "3 named personas, 1 shared rubric" },
  { oldWay: "Manual scheduling chaos", newWay: "Auto-booked on Google Calendar" },
  { oldWay: "Resume-only screening", newWay: "MCQ + coding + live video" },
  { oldWay: "Spreadsheets + WhatsApp + email", newWay: "Single recruiter cockpit" },
];

export function ComparisonTable() {
  const reduce = useReducedMotion();

  return (
    <section className="relative overflow-hidden border-b border-border bg-background">
      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <div className="mx-auto max-w-2xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted/60 px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
              Old way vs HireJays way
            </span>
            <h2 className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground">
              One side is a panic.<br className="hidden sm:block" />
              <span className="text-primary">The other is a calendar invite.</span>
            </h2>
          </div>

          {/* Header bar — only on lg+. Cleaner Figma framing: equal-weight
              white cards with persona color treatment differing only in border
              and chip — not a full color flood on the right side. */}
          <div className="mx-auto mt-12 md:mt-14 lg:mt-16 hidden max-w-5xl grid-cols-2 gap-3 lg:grid">
            <div className="rounded-base border border-border bg-card px-6 py-5 text-center shadow-figma-xs">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-2 py-0.5 text-[10px] uppercase tracking-[0.08em] font-semibold text-rose-700 ring-1 ring-rose-200 dark:bg-rose-500/15 dark:text-rose-300 dark:ring-rose-500/30">
                The old way
              </span>
              <div className="font-display mt-2 text-xl font-bold tracking-[-0.025em] text-foreground/60 line-through decoration-rose-400/60 decoration-2">
                60-day grind
              </div>
            </div>
            <div className="rounded-base border-2 border-primary bg-card px-6 py-5 text-center shadow-figma-md">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-2 py-0.5 text-[10px] uppercase tracking-[0.08em] font-semibold text-primary ring-1 ring-primary/30">
                The HireJays way
              </span>
              <div className="font-display mt-2 text-xl font-bold tracking-[-0.025em] text-foreground">
                18 days, end-to-end
              </div>
            </div>
          </div>

          <div className="mx-auto mt-3 max-w-5xl space-y-3">
            {ROWS.map((row, i) => (
              <motion.div
                key={row.oldWay}
                initial={false}
                animate={reduce ? undefined : { opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: i * 0.05, ease: [0.22, 1, 0.36, 1] }}
                className="grid grid-cols-1 gap-3 lg:grid-cols-2"
              >
                {/* Old way cell — muted, struck-through feel */}
                <div className={cn(
                  "flex min-h-[64px] items-center gap-3 rounded-base border border-border bg-muted/60 px-5 py-4 dark:bg-muted/40",
                  "text-muted-foreground",
                )}>
                  <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-rose-50 text-rose-600 ring-1 ring-rose-200 dark:bg-rose-500/15 dark:text-rose-300 dark:ring-rose-500/30">
                    <X className="h-3 w-3" strokeWidth={3.5} />
                  </span>
                  <span className="text-sm leading-snug">{row.oldWay}</span>
                </div>
                {/* New way cell — Figma "branded card" pattern: white surface,
                    brand-tinted left border accent, brand check chip. */}
                <div className={cn(
                  "relative flex min-h-[64px] items-center gap-3 rounded-base border border-border bg-card px-5 py-4 shadow-figma-xs",
                  "border-l-[3px] border-l-primary",
                )}>
                  <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-primary/10 text-primary ring-1 ring-primary/20">
                    <Check className="h-3 w-3" strokeWidth={3.5} />
                  </span>
                  <span className="text-sm font-medium leading-snug text-foreground">{row.newWay}</span>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
