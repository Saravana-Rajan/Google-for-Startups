/**
 * @fileoverview DashboardPreview — a stylised live-metrics dashboard mockup
 * wrapped in BrowserFrame, designed to look like a screenshot of the actual
 * recruiter dashboard (it isn't — it's pure JSX). Combines four KPI cards, a
 * stacked pipeline funnel, and a recent-activity feed. Bottom-half styled so
 * it tonally matches the real dashboard.
 */
"use client";

import { motion, useReducedMotion } from "framer-motion";
import {
  Briefcase,
  Users,
  Trophy,
  Clock,
  ArrowDown,
  ArrowUp,
} from "lucide-react";
import { BrowserFrame } from "./browser-frame";
import { cn } from "@/lib/utils";

// Restrained KPI palette — Figma uses a single brand color with semantic
// success/warning chips for delta. Icon backgrounds are tinted-not-bright.
const KPIS = [
  { label: "Active jobs", value: "7", delta: "+2", up: true, Icon: Briefcase, tone: "bg-blue-50 text-blue-600 dark:bg-blue-500/15 dark:text-blue-300" },
  { label: "In pipeline", value: "107", delta: "+18", up: true, Icon: Users, tone: "bg-primary/10 text-primary" },
  { label: "Hires this month", value: "4", delta: "+1", up: true, Icon: Trophy, tone: "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300" },
  { label: "Avg days-to-hire", value: "18", delta: "−3", up: false, Icon: Clock, tone: "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300" },
];

// Funnel — single-color brand bars at varying intensity rather than rainbow
// stripe. Reads as a real product chart, not a gradient demo.
const FUNNEL = [
  { label: "Sourced", count: 47, intensity: 1.0 },
  { label: "MCQ", count: 28, intensity: 0.92 },
  { label: "Coding", count: 14, intensity: 0.84 },
  { label: "Tech-1", count: 8, intensity: 0.76 },
  { label: "Tech-2", count: 4, intensity: 0.68 },
  { label: "HR", count: 3, intensity: 0.6 },
  { label: "Offered", count: 2, intensity: 0.52 },
  { label: "Hired", count: 1, intensity: 0.44 },
];

const ACTIVITY = [
  { agent: "HireJays", msg: "Scored 5 new resumes for Senior Backend Engineer", when: "2 min ago", tone: "bg-primary" },
  { agent: "Cheat Detector", msg: "Flagged candidate #122 — tab-switching", when: "12 min ago", tone: "bg-rose-500" },
  { agent: "Sourcer", msg: "Pulled 14 candidates from Naukri", when: "28 min ago", tone: "bg-sky-500" },
  { agent: "Coding Eval", msg: "Karthik Iyer — 87/100", when: "44 min ago", tone: "bg-emerald-500" },
  { agent: "Scheduler", msg: "Arjun (Tech-1) booked at 11:00 IST tomorrow", when: "1 hr ago", tone: "bg-amber-500" },
];

export function DashboardPreview() {
  const reduce = useReducedMotion();
  const max = Math.max(...FUNNEL.map((f) => f.count));

  return (
    <section className="relative overflow-hidden border-b border-border bg-muted/40 dark:bg-muted/30">
      {/* Top wash — single restrained brand tint */}
      <div
        aria-hidden
        className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_50%_30%_at_50%_0%,hsl(var(--primary)/0.06),transparent_70%)]"
      />

      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <div className="mx-auto max-w-2xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-background px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground shadow-figma-xs">
              Recruiter cockpit
            </span>
            <h2 className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground">
              Every hire, <span className="text-primary">one screen</span>.
            </h2>
            <p className="mt-5 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-xl mx-auto">
              Live KPIs, the full pipeline funnel, and a streaming activity feed
              from all 15 agents. No dashboards to wire up — it&apos;s just on.
            </p>
          </div>

          <motion.div
            initial={false}
            animate={reduce ? undefined : { opacity: 1, y: 0 }}
            transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
            className="relative mx-auto mt-12 md:mt-14 lg:mt-16 max-w-6xl"
          >
          {/* Soft single-color glow under — subtle, brand-only */}
          <div
            aria-hidden
            className="absolute -inset-6 -z-10 rounded-[36px] bg-[radial-gradient(ellipse_70%_40%_at_50%_50%,hsl(var(--primary)/0.10),transparent_70%)] blur-2xl"
          />

          <BrowserFrame url="app.hirejays.in/dashboard" accent>
            <div className="bg-background">
              {/* Page header */}
              <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
                <div>
                  <div className="font-display text-base font-bold tracking-[-0.02em] text-foreground">
                    Hiring overview
                  </div>
                  <div className="mt-0.5 text-[10px] text-muted-foreground">
                    Updated just now · 15 agents online
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 ring-1 ring-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-500/30">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                    All systems green
                  </span>
                </div>
              </div>

              {/* KPI grid — Figma card pattern: white surface, 1px border,
                  shadow-figma-xs. Tinted icon chip (no rainbow gradients). */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 p-5">
                {KPIS.map((k, i) => (
                  <motion.div
                    key={k.label}
                    initial={false}
                    animate={reduce ? undefined : { opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: 0.1 + i * 0.07 }}
                    className="relative overflow-hidden rounded-xl border border-border bg-card p-4 shadow-figma-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span
                        className={cn(
                          "grid h-9 w-9 place-items-center rounded-lg",
                          k.tone,
                        )}
                      >
                        <k.Icon className="h-4 w-4" />
                      </span>
                      <span
                        className={cn(
                          "inline-flex items-center gap-0.5 rounded-full px-1.5 py-0.5 text-[10px] font-semibold tabular-nums",
                          // Both up=true (more pipeline) and up=false on
                          // days-to-hire are GOOD — both use emerald.
                          "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-500/30",
                        )}
                      >
                        {k.up ? <ArrowUp className="h-2.5 w-2.5" /> : <ArrowDown className="h-2.5 w-2.5" />}
                        {k.delta}
                      </span>
                    </div>
                    <div className="mt-4 font-display text-[28px] font-bold tabular-nums tracking-[-0.025em] text-foreground leading-none">
                      {k.value}
                    </div>
                    <div className="mt-1.5 text-[11px] text-muted-foreground">{k.label}</div>
                  </motion.div>
                ))}
              </div>

              {/* Funnel + activity */}
              <div className="grid grid-cols-1 lg:grid-cols-[1.4fr_1fr] gap-5 px-5 pb-5">
                {/* Funnel — single-brand-color bars at varying intensity */}
                <div className="rounded-xl border border-border bg-card p-5 shadow-figma-xs">
                  <div className="mb-5 flex items-center justify-between">
                    <span className="text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
                      Pipeline funnel · 7 open roles
                    </span>
                    <span className="text-[10px] text-muted-foreground">
                      Sourced → Hired
                    </span>
                  </div>
                  <div className="space-y-2.5">
                    {FUNNEL.map((f, i) => (
                      <div key={f.label} className="grid grid-cols-[80px_1fr_40px] items-center gap-3">
                        <div className="text-right text-[11px] font-medium text-foreground/75 tabular-nums">{f.label}</div>
                        <div className="relative h-5 overflow-hidden rounded-md bg-muted">
                          <motion.div
                            initial={reduce ? false : { width: 0 }}
                            animate={{ width: `${(f.count / max) * 100}%` }}
                            transition={{ duration: 0.9, delay: 0.4 + i * 0.06, ease: [0.22, 1, 0.36, 1] }}
                            className="h-full rounded-md bg-primary"
                            style={{ opacity: f.intensity }}
                          />
                        </div>
                        <div className="text-right font-display text-sm font-bold tabular-nums text-foreground">
                          {f.count}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Activity feed */}
                <div className="rounded-xl border border-border bg-card p-5 shadow-figma-xs">
                  <div className="mb-4 flex items-center justify-between">
                    <span className="text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
                      Recent activity
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[9px] font-semibold text-emerald-700 ring-1 ring-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-500/30">
                      <span className="relative flex h-1.5 w-1.5">
                        <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
                        <span className="relative h-1.5 w-1.5 rounded-full bg-emerald-500" />
                      </span>
                      live
                    </span>
                  </div>
                  <div className="space-y-2.5">
                    {ACTIVITY.map((a, i) => (
                      <motion.div
                        key={a.msg}
                        initial={reduce ? false : { opacity: 0, x: -8 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.4, delay: 0.5 + i * 0.08 }}
                        className="flex items-start gap-2.5"
                      >
                        <span className={cn("mt-1 grid h-2 w-2 shrink-0 place-items-center rounded-full", a.tone)} />
                        <div className="min-w-0 flex-1">
                          <div className="text-[11px] leading-tight">
                            <span className="font-semibold">{a.agent}</span>{" "}
                            <span className="text-foreground/70">{a.msg}</span>
                          </div>
                          <div className="mt-0.5 text-[10px] text-muted-foreground">{a.when}</div>
                        </div>
                      </motion.div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </BrowserFrame>
        </motion.div>
        </div>
      </div>
    </section>
  );
}
