/**
 * @fileoverview Lightweight accordion (no Radix dependency required) for the
 * landing FAQ. One item open at a time. Animates open/close height with
 * framer-motion's `AnimatePresence` so it stays smooth without layout jank.
 * Honours `prefers-reduced-motion`.
 */
"use client";

import * as React from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Plus, Minus } from "lucide-react";
import { cn } from "@/lib/utils";

interface FAQItem {
  q: string;
  a: React.ReactNode;
}

const ITEMS: FAQItem[] = [
  {
    q: "Will candidates feel like they're talking to a robot?",
    a: (
      <>
        Surprisingly, no. Arjun, Vikram and Ananya are voiced via HeyGen on
        real human likenesses, with personalities that match the round they
        run. Candidates rated their interview experience{" "}
        <strong className="text-foreground">4.8/5</strong> — higher than 78%
        of human-led panels in our pilot.
      </>
    ),
  },
  {
    q: "Is this legal? Compliance with India hiring laws?",
    a: (
      <>
        Yes. HireJays is designed India-first: PII is stored only in
        ap-south-1, every AI decision is logged with an explainability trail,
        and the candidate is told upfront they&apos;re interviewing with an
        AI persona. Final hiring decisions are signed off by a human
        recruiter. The platform is PCI-DSS aware for payroll handoff.
      </>
    ),
  },
  {
    q: "What if a candidate's webcam is blocked or they have a bad connection?",
    a: (
      <>
        The candidate portal performs a pre-interview readiness check
        (mic, cam, bandwidth). If something fails mid-call, the session
        auto-pauses and the Scheduler agent silently re-books for the next
        slot. We&apos;ve never lost a candidate to a tech glitch in pilot.
      </>
    ),
  },
  {
    q: "Can humans review or override AI decisions?",
    a: (
      <>
        Always. Every round produces a structured score, a written rationale,
        and the full transcript. Recruiters can override pass/fail at any
        stage from the dashboard, and overrides feed back into the rubric
        weighting for the next batch of candidates.
      </>
    ),
  },
  {
    q: "How does it integrate with our existing ATS?",
    a: (
      <>
        Out of the box: Greenhouse, Lever, Zoho Recruit, and Naukri RMS via
        webhook + REST. Custom ATS? We expose a candidate-export API and a
        Zapier/Make connector. The dashboard can also stand alone if you want
        to phase out a creaking ATS entirely.
      </>
    ),
  },
];

export function FAQAccordion() {
  const reduce = useReducedMotion();
  const [openIdx, setOpenIdx] = React.useState<number | null>(0);

  return (
    <section
      id="faq"
      className="relative border-b border-border bg-muted/40 dark:bg-muted/30"
    >
      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <div className="mx-auto max-w-2xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-background px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground shadow-figma-xs">
              Things people ask
            </span>
            <h2 className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground">
              Frequently asked.
            </h2>
          </div>

          <div className="mx-auto mt-12 md:mt-14 lg:mt-16 max-w-3xl space-y-3">
            {ITEMS.map((item, i) => {
              const open = openIdx === i;
              return (
                <div
                  key={item.q}
                  className={cn(
                    "overflow-hidden rounded-base border bg-card transition-all",
                    open
                      ? "border-primary shadow-figma-md"
                      : "border-border shadow-figma-xs hover:border-border/80",
                  )}
                >
                  <button
                    type="button"
                    onClick={() => setOpenIdx(open ? null : i)}
                    aria-expanded={open}
                    className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left"
                  >
                    <span className={cn(
                      "font-display text-base md:text-[17px] font-semibold tracking-[-0.015em]",
                      open ? "text-foreground" : "text-foreground/90",
                    )}>
                      {item.q}
                    </span>
                    <span
                      className={cn(
                        "grid h-7 w-7 shrink-0 place-items-center rounded-full transition-all duration-300",
                        open
                          ? "bg-primary text-primary-foreground rotate-180"
                          : "bg-muted text-muted-foreground rotate-0",
                      )}
                    >
                      {open ? <Minus className="h-3.5 w-3.5" strokeWidth={2.5} /> : <Plus className="h-3.5 w-3.5" strokeWidth={2.5} />}
                    </span>
                  </button>
                  <AnimatePresence initial={false}>
                    {open && (
                      <motion.div
                        key="content"
                        initial={reduce ? { height: "auto", opacity: 1 } : { height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={reduce ? { height: 0, opacity: 0 } : { height: 0, opacity: 0 }}
                        transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
                        className="overflow-hidden"
                      >
                        <div className="px-5 pb-5 text-sm md:text-base leading-[1.6] text-muted-foreground border-t border-border pt-4">
                          {item.a}
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
