/**
 * @fileoverview CustomerLogoWall — HireVue-style trust band rendered as a 5x2
 * grid of monochrome text-based "logo" placeholders. Each logo uses a
 * distinctive typographic treatment (weight, tracking, italic) to feel like
 * a real wordmark rather than placeholder text. 60% opacity by default,
 * 100% on hover for tactile polish. Theme-aware through `text-foreground`.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface BrandLogo {
  name: string;
  /** Tailwind classes that style the wordmark per-brand. */
  className: string;
  /** Optional rendered children — used when the mark is more than text. */
  render?: React.ReactNode;
}

// Each "logo" is a stylised wordmark. We deliberately keep them monochrome
// (currentColor) so they sit on a single tonal plane and don't compete with
// the rest of the page.
const BRANDS: BrandLogo[] = [
  {
    name: "Razorpay",
    className: "font-sans font-bold tracking-[-0.04em]",
  },
  {
    name: "Zerodha",
    className: "font-display font-extrabold tracking-[-0.025em] uppercase",
  },
  {
    name: "Flipkart",
    className: "font-sans italic font-bold tracking-[-0.02em]",
  },
  {
    name: "CRED",
    className: "font-mono font-bold tracking-[0.18em] uppercase",
  },
  {
    name: "Swiggy",
    className: "font-sans font-bold tracking-[-0.03em] lowercase",
  },
  {
    name: "Acme/Tech",
    className: "font-display font-bold tracking-[-0.025em]",
  },
  {
    name: "postman",
    className: "font-sans font-bold tracking-[-0.02em] lowercase",
  },
  {
    name: "Freshworks",
    className: "font-display font-bold tracking-[-0.025em]",
  },
  {
    name: "ZOHO",
    className: "font-sans font-bold tracking-[0.06em]",
  },
  {
    name: "OLA",
    className: "font-display font-extrabold tracking-[0.04em]",
  },
];

export function CustomerLogoWall() {
  const reduce = useReducedMotion();

  return (
    <section
      aria-labelledby="logo-wall-heading"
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
              Trusted by India&apos;s fastest-growing companies
            </span>
            <h2
              id="logo-wall-heading"
              className="font-display mt-5 text-3xl sm:text-4xl md:text-[42px] lg:text-5xl font-bold tracking-[-0.035em] leading-[1.05] text-foreground"
            >
              From 30-person startups to 3,000-person scale-ups.
            </h2>
          </motion.div>

          {/* 5x2 grid: 2 columns on phone, 5 on lg. Hairline grid lines
              between cells echo HireVue's logo wall pattern. */}
          <motion.ul
            role="list"
            aria-label="Customer logos"
            initial={reduce ? false : { opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.7, delay: 0.15 }}
            className="mt-12 md:mt-14 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 divide-x divide-y divide-border border border-border rounded-base overflow-hidden bg-card shadow-figma-xs"
          >
            {BRANDS.map((b) => (
              <li
                key={b.name}
                className="group relative flex h-20 md:h-24 items-center justify-center px-4 transition-colors hover:bg-muted/40"
              >
                <span
                  className={cn(
                    // 28px target for visual height (text-[26px] ≈ cap-height 19px)
                    "text-[26px] md:text-[28px] leading-none text-foreground/60 transition-all duration-200 group-hover:text-foreground group-hover:opacity-100 opacity-100",
                    b.className,
                  )}
                  aria-label={b.name}
                >
                  {b.render ?? b.name}
                </span>
              </li>
            ))}
          </motion.ul>

          {/* Tertiary CTA — sprinkled per spec ("after Logo wall") */}
          <div className="mt-8 text-center">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:text-[hsl(225,84%,42%)] transition-colors"
            >
              Trusted by 800+ teams · See for yourself
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
