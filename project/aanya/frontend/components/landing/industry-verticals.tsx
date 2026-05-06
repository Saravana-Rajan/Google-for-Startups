/**
 * @fileoverview IndustryVerticals — 4-card industry segmentation row in the
 * HireVue style. Each card carries an icon, the vertical name, a one-line
 * description and a quantitative footer ("we hire X in Y days on average").
 * Layout: 4-col on lg, 2x2 on md, single-col on phones. Cards are
 * theme-aware and use the standard Figma card pattern.
 */
"use client";

import * as React from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Code2, Layers, Rocket, Briefcase } from "lucide-react";
import { cn } from "@/lib/utils";

interface Vertical {
  id: string;
  Icon: React.ElementType;
  name: string;
  description: string;
  footer: string;
  chip: string;
}

const VERTICALS: Vertical[] = [
  {
    id: "tech",
    Icon: Code2,
    name: "Tech / Product",
    description:
      "Engineers, PMs, designers. ATS-grade screening with role-specific code tests.",
    footer: "We hire for backend roles in 18 days on average.",
    chip: "bg-blue-50 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300",
  },
  {
    id: "it-services",
    Icon: Layers,
    name: "IT Services",
    description:
      "Bulk hiring for staff aug. 100+ candidates per week through every funnel stage.",
    footer: "We hire for staff aug roles in 12 days on average.",
    chip: "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300",
  },
  {
    id: "saas-startups",
    Icon: Rocket,
    name: "SaaS / Startups",
    description:
      "Hyper-fast hiring with personality-fit checks for 5–50 person teams.",
    footer: "We hire for early-stage roles in 9 days on average.",
    chip: "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300",
  },
  {
    id: "consulting",
    Icon: Briefcase,
    name: "Consulting",
    description:
      "Senior partners + analysts. Multi-round panels with AI-only first 3 rounds.",
    footer: "We hire for partner-track roles in 24 days on average.",
    chip: "bg-primary/10 text-primary",
  },
];

export function IndustryVerticals() {
  const reduce = useReducedMotion();

  return (
    <section
      aria-labelledby="verticals-heading"
      className="relative border-b border-border bg-background"
    >
      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <motion.div
            initial={reduce ? false : { opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            className="mx-auto max-w-2xl text-center"
          >
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted/60 px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
              Built for Indian operators
            </span>
            <h2
              id="verticals-heading"
              className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground"
            >
              Every industry hires differently. So do we.
            </h2>
            <p className="mt-5 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-xl mx-auto">
              Pre-tuned playbooks for the four hiring shapes we see most across
              India. Bring the role — we bring the funnel.
            </p>
          </motion.div>

          <div className="mt-12 md:mt-14 lg:mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-5">
            {VERTICALS.map((v, i) => (
              <motion.article
                key={v.id}
                initial={reduce ? false : { opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.5,
                  delay: 0.1 + i * 0.06,
                  ease: [0.22, 1, 0.36, 1],
                }}
                className="group relative flex flex-col rounded-base border border-border bg-card p-5 md:p-6 shadow-figma-xs transition-all hover:shadow-figma-md hover:-translate-y-0.5"
              >
                <span
                  className={cn(
                    "grid h-10 w-10 place-items-center rounded-lg",
                    v.chip,
                  )}
                >
                  <v.Icon className="h-5 w-5" strokeWidth={2} />
                </span>

                <h3 className="font-display mt-5 text-lg font-bold tracking-[-0.02em] leading-[1.2] text-foreground">
                  {v.name}
                </h3>
                <p className="mt-2 text-sm leading-[1.55] text-muted-foreground flex-1">
                  {v.description}
                </p>

                <div className="mt-5 border-t border-border pt-4 text-[12px] font-medium text-foreground/75 leading-snug">
                  {v.footer}
                </div>
              </motion.article>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
