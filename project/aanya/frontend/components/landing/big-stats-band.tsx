/**
 * @fileoverview BigStatsBand — high-contrast dark stats section in the
 * HireVue style. Always renders in dark mode (bg-zinc-950) regardless of
 * site theme to provide visual rhythm against the light surrounding
 * sections. Four enormous numbers, each with a quiet label below, plus a
 * caption row with provenance + a tertiary CTA.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight } from "lucide-react";

interface Stat {
  value: string;
  label: string;
}

const STATS: Stat[] = [
  { value: "5x", label: "Faster time-to-fill" },
  { value: "₹1.85L", label: "Saved per hire" },
  { value: "97%", label: "Less HR human time" },
  { value: "4.8/5", label: "Candidate satisfaction" },
];

export function BigStatsBand() {
  const reduce = useReducedMotion();

  return (
    <section
      aria-labelledby="big-stats-heading"
      // Always-dark slab — explicit zinc-950 keeps the contrast even in
      // light mode (the spec calls this out as the only by-default-dark
      // section). Subtle radial vignette for depth.
      className="relative overflow-hidden border-b border-zinc-900 bg-zinc-950 text-white"
    >
      <div
        aria-hidden
        className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_60%_50%_at_50%_50%,hsl(225,84%,49%/0.18),transparent_70%)]"
      />
      {/* Hairline grid hint */}
      <div
        aria-hidden
        className="absolute inset-0 -z-10 opacity-[0.08]"
        style={{
          backgroundImage:
            "linear-gradient(to right, white 1px, transparent 1px), linear-gradient(to bottom, white 1px, transparent 1px)",
          backgroundSize: "48px 48px",
          maskImage:
            "radial-gradient(ellipse 60% 60% at 50% 50%, black, transparent 75%)",
        }}
      />

      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <motion.div
            initial={reduce ? false : { opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            className="mx-auto max-w-2xl text-center"
          >
            <span className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/5 px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-white/70 backdrop-blur">
              By the numbers
            </span>
            <h2
              id="big-stats-heading"
              className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl font-bold tracking-[-0.035em] leading-[1.05] text-white"
            >
              The unit economics speak for themselves.
            </h2>
          </motion.div>

          <ul
            role="list"
            className="mt-12 md:mt-14 lg:mt-16 grid grid-cols-2 lg:grid-cols-4 gap-y-12 gap-x-6 md:gap-x-8"
          >
            {STATS.map((s, i) => (
              <motion.li
                key={s.label}
                initial={reduce ? false : { opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.55,
                  delay: 0.15 + i * 0.08,
                  ease: [0.22, 1, 0.36, 1],
                }}
                className="text-center md:text-left"
              >
                <div
                  className="font-display text-5xl sm:text-6xl md:text-7xl lg:text-[88px] font-bold tracking-[-0.04em] leading-none text-white tabular-nums"
                  aria-label={`${s.value} ${s.label}`}
                >
                  {s.value}
                </div>
                <div
                  aria-hidden
                  className="mx-auto md:mx-0 mt-4 h-px w-10 bg-white/25"
                />
                <div className="mt-3 text-sm md:text-[15px] font-medium text-white/65 leading-snug">
                  {s.label}
                </div>
              </motion.li>
            ))}
          </ul>

          <div className="mt-12 md:mt-14 flex flex-col items-center gap-4 border-t border-white/10 pt-8 md:flex-row md:justify-between">
            <p className="text-xs md:text-[13px] text-white/55 text-center md:text-left">
              Pilot data · 7 jobs · 312 candidates · India · April–May 2026
            </p>
            <Link
              href="/dashboard/insights"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-white hover:text-white/80 transition-colors"
            >
              See the math behind these numbers
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
