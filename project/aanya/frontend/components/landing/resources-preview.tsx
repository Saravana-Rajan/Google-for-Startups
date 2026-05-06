/**
 * @fileoverview ResourcesPreview — three resource library cards (whitepaper,
 * blog, case study) shown as a clean magazine-style row. Each card has a
 * type badge, headline, meta-line and CTA link. Layout: 3-col on lg, 1-col
 * on phones. The dotted thumbnail panel keeps the row visually structured
 * without needing real cover artwork.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, FileText, BookOpen, BarChart3 } from "lucide-react";
import { cn } from "@/lib/utils";

interface Resource {
  id: string;
  type: "WHITEPAPER" | "BLOG" | "CASE STUDY";
  Icon: React.ElementType;
  title: string;
  meta: string;
  cta: string;
  /** Tailwind class for the type-badge color tint. */
  badgeClass: string;
  /** Tailwind class for the thumbnail accent surface. */
  thumbClass: string;
}

const RESOURCES: Resource[] = [
  {
    id: "wp-2026",
    type: "WHITEPAPER",
    Icon: FileText,
    title: "The State of Indian Tech Hiring 2026",
    meta: "47 pages · Updated April 2026",
    cta: "Download free",
    badgeClass: "bg-primary/10 text-primary",
    thumbClass:
      "bg-gradient-to-br from-primary/15 via-primary/5 to-transparent",
  },
  {
    id: "blog-grader",
    type: "BLOG",
    Icon: BookOpen,
    title: "Why we open-sourced our coding-test grader",
    meta: "8-min read · Engineering",
    cta: "Read article",
    badgeClass:
      "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300",
    thumbClass:
      "bg-gradient-to-br from-emerald-500/15 via-emerald-500/5 to-transparent",
  },
  {
    id: "cs-razorpay",
    type: "CASE STUDY",
    Icon: BarChart3,
    title:
      "How Razorpay scaled hiring to 200 people without a dedicated HR team",
    meta: "12-min read · Operations",
    cta: "Download PDF",
    badgeClass:
      "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300",
    thumbClass:
      "bg-gradient-to-br from-amber-500/15 via-amber-500/5 to-transparent",
  },
];

export function ResourcesPreview() {
  const reduce = useReducedMotion();

  return (
    <section
      aria-labelledby="resources-heading"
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
              From our team
            </span>
            <h2
              id="resources-heading"
              className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground"
            >
              Reading the research, so you don&apos;t have to.
            </h2>
          </motion.div>

          <div className="mt-12 md:mt-14 lg:mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {RESOURCES.map((r, i) => (
              <motion.article
                key={r.id}
                initial={reduce ? false : { opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.5,
                  delay: 0.1 + i * 0.08,
                  ease: [0.22, 1, 0.36, 1],
                }}
                className="group relative flex flex-col rounded-base border border-border bg-card overflow-hidden shadow-figma-xs transition-all hover:shadow-figma-md hover:-translate-y-0.5"
              >
                {/* Stylised thumbnail */}
                <div
                  className={cn(
                    "relative h-32 md:h-36 border-b border-border overflow-hidden",
                    r.thumbClass,
                  )}
                >
                  <div className="absolute inset-0 bg-dots opacity-40" />
                  <div className="absolute inset-0 grid place-items-center">
                    <r.Icon className="h-10 w-10 text-foreground/40" strokeWidth={1.5} />
                  </div>
                </div>

                <div className="flex flex-col flex-1 p-5 md:p-6">
                  <span
                    className={cn(
                      "inline-flex items-center self-start rounded-full px-2 py-0.5 text-[10px] uppercase tracking-[0.1em] font-bold",
                      r.badgeClass,
                    )}
                  >
                    {r.type}
                  </span>

                  <h3 className="font-display mt-4 text-base md:text-lg font-bold tracking-[-0.02em] leading-[1.3] text-foreground">
                    {r.title}
                  </h3>
                  <div className="mt-2 text-[12px] text-muted-foreground">
                    {r.meta}
                  </div>

                  <Link
                    href="#"
                    className="mt-auto pt-5 inline-flex items-center gap-1 text-[13px] font-semibold text-primary hover:gap-1.5 transition-all"
                  >
                    {r.cta}
                    <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                  </Link>
                </div>
              </motion.article>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
