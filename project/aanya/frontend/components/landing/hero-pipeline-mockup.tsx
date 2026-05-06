/**
 * @fileoverview HeroPipelineMockup — the right-hand "live pipeline" panel for
 * the hero. Wraps the existing HeroFunnelDiagram in a layered set of stacked
 * shadow cards (parallax depth), adds a floating candidate-avatar ticker, and
 * gently breathes via framer-motion. Designed to feel like a real product
 * surface, not a static screenshot.
 */
"use client";

import { motion, useReducedMotion } from "framer-motion";
import { Sparkles } from "lucide-react";
import { BrowserFrame } from "./browser-frame";
import { HeroFunnelDiagram } from "@/components/hero-funnel-diagram";
import { cn } from "@/lib/utils";

// Mock candidate avatars for the floating ticker — flat solid colors per
// action type so the activity row reads as a real product feed (not a
// rainbow demo).
const CANDIDATE_TICKER = [
  { initials: "KI", name: "Karthik I.", color: "bg-blue-600", action: "passed Tech-1" },
  { initials: "AR", name: "Anjali R.", color: "bg-emerald-600", action: "offer accepted" },
  { initials: "RM", name: "Rahul M.", color: "bg-primary", action: "MCQ 26/30" },
  { initials: "KI", name: "Kavya I.", color: "bg-amber-500", action: "HR scheduled" },
];

export function HeroPipelineMockup() {
  const reduce = useReducedMotion();

  return (
    <div className="relative">
      {/* Single brand-tinted glow behind — no rainbow, no double-stack chaos */}
      <div
        aria-hidden
        className="absolute -inset-8 -z-10 rounded-[36px] bg-[radial-gradient(ellipse_70%_60%_at_50%_50%,hsl(var(--primary)/0.18),transparent_70%)] blur-3xl"
      />
      {/* Single subtle parallax layer */}
      <div
        aria-hidden
        className="absolute -right-3 -bottom-3 -z-10 hidden h-3/4 w-3/4 rounded-2xl border border-border bg-card shadow-figma-md sm:block"
      />

      {/* Main card with browser chrome */}
      <motion.div
        animate={
          reduce ? undefined : { y: [0, -6, 0] }
        }
        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
      >
        <BrowserFrame url="app.hirejays.in/dashboard" accent>
          <div className="relative bg-card">
            {/* Compact header inside the mockup */}
            <div className="flex items-center justify-between border-b border-border bg-muted/30 px-4 py-2.5">
              <div className="flex items-center gap-2">
                <span className="inline-flex h-5 w-5 items-center justify-center rounded-md bg-primary text-[10px] font-bold text-primary-foreground">
                  H
                </span>
                <span className="font-display text-xs font-bold tracking-[-0.02em] text-foreground">
                  HireJays
                </span>
                <span className="hidden text-[10px] text-muted-foreground sm:inline">
                  · live pipeline
                </span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 ring-1 ring-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-500/30">
                  <span className="relative flex h-1.5 w-1.5">
                    <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
                    <span className="relative h-1.5 w-1.5 rounded-full bg-emerald-500" />
                  </span>
                  live
                </span>
              </div>
            </div>

            {/* Funnel diagram */}
            <div className="px-2 py-3">
              <HeroFunnelDiagram />
            </div>

            {/* Candidate ticker — floating chips at the bottom */}
            <div className="border-t border-border/60 bg-muted/40 px-4 py-3">
              <div className="mb-2 flex items-center gap-1.5 text-[10px] uppercase tracking-wider font-semibold text-muted-foreground">
                <Sparkles className="h-3 w-3 text-primary" />
                Recent activity
              </div>
              <div className="space-y-1.5">
                {CANDIDATE_TICKER.map((c, i) => (
                  <motion.div
                    key={c.initials + i}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{
                      duration: 0.4,
                      delay: 1.6 + i * 0.5,
                      ease: [0.22, 1, 0.36, 1],
                    }}
                    className="flex items-center gap-2 rounded-md border border-border bg-card px-2 py-1.5 text-[11px] shadow-figma-xs"
                  >
                    <span
                      className={cn(
                        "grid h-5 w-5 place-items-center rounded-full text-[9px] font-bold text-white shrink-0",
                        c.color,
                      )}
                    >
                      {c.initials}
                    </span>
                    <span className="font-semibold text-foreground">{c.name}</span>
                    <span className="text-muted-foreground truncate">{c.action}</span>
                  </motion.div>
                ))}
              </div>
            </div>
          </div>
        </BrowserFrame>
      </motion.div>

      {/* Floating mini-card overlay — top-right, signals a new event */}
      <motion.div
        initial={{ opacity: 0, x: 12, y: -8 }}
        animate={{ opacity: 1, x: 0, y: 0 }}
        transition={{ duration: 0.6, delay: 1.2, ease: [0.22, 1, 0.36, 1] }}
        className="absolute -right-4 top-16 hidden md:block"
      >
        <div className="rounded-xl border border-border bg-card px-3 py-2.5 shadow-figma-md">
          <div className="flex items-center gap-2.5">
            <div className="grid h-8 w-8 place-items-center rounded-full bg-emerald-500 text-[11px] font-bold text-white">
              AR
            </div>
            <div className="min-w-0">
              <div className="text-[11px] font-semibold leading-tight text-foreground">
                Anjali Reddy
              </div>
              <div className="text-[10px] text-emerald-600 dark:text-emerald-400 leading-tight font-medium">
                accepted offer · ₹18.5 LPA
              </div>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Floating mini-card overlay — bottom-left, "Vikram booked" */}
      <motion.div
        initial={{ opacity: 0, x: -12, y: 8 }}
        animate={{ opacity: 1, x: 0, y: 0 }}
        transition={{ duration: 0.6, delay: 1.6, ease: [0.22, 1, 0.36, 1] }}
        className="absolute -left-4 bottom-24 hidden lg:block"
      >
        <div className="rounded-xl border border-border bg-card px-3 py-2.5 shadow-figma-md">
          <div className="flex items-center gap-2.5">
            <div className="grid h-8 w-8 place-items-center rounded-full bg-teal-600 text-[11px] font-bold text-white">
              V
            </div>
            <div className="min-w-0">
              <div className="text-[11px] font-semibold leading-tight text-foreground">
                Vikram booked Tech-2
              </div>
              <div className="text-[10px] text-muted-foreground leading-tight">
                tomorrow · 14:00 IST
              </div>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
