/**
 * @fileoverview Final call-to-action section. Big confident statement,
 * three CTAs (Try the demo / Talk to founder / View on GitHub), founder
 * signature block, and a slowly-pulsing brand-gradient backdrop. Designed
 * to be the dramatic close before the footer.
 */
"use client";

import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Github, MessageSquare } from "lucide-react";
import { Button } from "@/components/ui/button";

export function FinalCTA() {
  const reduce = useReducedMotion();

  return (
    <section
      id="cta"
      className="relative overflow-hidden border-b border-border/60"
    >
      {/* Restrained background — single brand wash + tight grid. */}
      <div aria-hidden className="absolute inset-0 -z-10">
        <motion.div
          className="absolute left-1/2 top-1/2 h-[760px] w-[760px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-[radial-gradient(circle,hsl(var(--primary)/0.14),transparent_65%)] blur-3xl"
          animate={reduce ? undefined : { scale: [1, 1.05, 1], opacity: [0.85, 1, 0.85] }}
          transition={{ duration: 10, repeat: Infinity, ease: "easeInOut" }}
        />
        {/* Tight grid */}
        <div className="absolute inset-0 bg-grid opacity-[0.25] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_50%,black,transparent)]" />
      </div>

      <div className="container relative py-16 md:py-20 lg:py-24 text-center">
        <div className="mx-auto max-w-7xl">
          <motion.div
            initial={false}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
          >
            <span className="inline-flex items-center gap-1.5 rounded-full border border-primary/30 bg-primary/10 px-3 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-primary backdrop-blur">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inset-0 rounded-full bg-primary brand-ping" />
                <span className="relative h-1.5 w-1.5 rounded-full bg-primary" />
              </span>
              Demo is live & wired to mock data
            </span>

            <h2 className="font-display mx-auto mt-6 max-w-4xl text-4xl sm:text-5xl md:text-6xl lg:text-7xl xl:text-[80px] font-bold tracking-[-0.04em] leading-[1.0] text-foreground">
              Stop reading resumes.<br className="hidden sm:block" />
              <span className="text-primary">Start meeting hires.</span>
            </h2>

            <p className="mx-auto mt-6 max-w-xl text-base md:text-lg text-muted-foreground leading-[1.55]">
              Open the recruiter dashboard or step into the candidate portal —
              the full demo runs against live mock data. Every button works.
            </p>

            <div className="mt-10 flex flex-col items-stretch sm:items-center gap-3 sm:flex-row sm:justify-center">
              <Button
                asChild
                size="lg"
                className="h-12 gap-2 px-6 text-sm font-semibold rounded-[10px] bg-primary text-primary-foreground hover:bg-[hsl(225,84%,42%)] shadow-figma-sm hover:shadow-figma-md transition-all"
              >
                <Link href="/dashboard">
                  Try the demo
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button
                asChild
                size="lg"
                variant="outline"
                className="h-12 gap-2 px-5 text-sm font-semibold rounded-[10px] border-border bg-background hover:bg-muted/60 shadow-figma-xs"
              >
                <a href="mailto:hello@hirejays.in">
                  <MessageSquare className="h-4 w-4" />
                  Talk to founder
                </a>
              </Button>
              <Button
                asChild
                size="lg"
                variant="ghost"
                className="h-12 gap-2 px-5 text-sm font-semibold rounded-[10px]"
              >
                <a href="https://github.com" target="_blank" rel="noreferrer noopener">
                  <Github className="h-4 w-4" />
                  View on GitHub
                </a>
              </Button>
            </div>

            {/* Founder signature — flat brand chip, no rainbow gradient */}
            <div className="mx-auto mt-12 md:mt-14 inline-flex items-center gap-3 rounded-full border border-border bg-card px-4 py-2 shadow-figma-xs">
              <div className="grid h-9 w-9 place-items-center rounded-full bg-primary font-display text-sm font-bold text-primary-foreground">
                SR
              </div>
              <div className="text-left">
                <div className="text-[12px] font-semibold tracking-[-0.01em] text-foreground">
                  Saravanarajan &amp; team · Bengaluru
                </div>
                <div className="text-[10px] text-muted-foreground">
                  Built solo in 7 weeks · ships every Tuesday
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
