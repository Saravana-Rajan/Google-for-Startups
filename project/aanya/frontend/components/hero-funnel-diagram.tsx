/**
 * @fileoverview Live animated funnel diagram for the landing hero.
 *
 * Renders the multi-agent hiring funnel as a stacked vertical card stack:
 * each stage is a small "agent" pill showing the count and which agent owns
 * the step. Numbers tick up from 0 on mount; a flowing accent line traces
 * candidates falling through the stages. Pure SVG + framer-motion + Tailwind.
 */
"use client";

import { motion, useReducedMotion } from "framer-motion";
import {
  Search,
  FileText,
  Code2,
  Cpu,
  Server,
  Heart,
  FileSignature,
  PartyPopper,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { AnimatedCounter } from "@/components/animated-counter";

interface Stage {
  label: string;
  count: number;
  agent: string;
  Icon: React.ComponentType<{ className?: string }>;
  tone: string;
}

const STAGES: Stage[] = [
  { label: "Sourced", count: 47, agent: "Sourcer", Icon: Search, tone: "from-indigo-500 to-violet-500" },
  { label: "MCQ", count: 28, agent: "MCQ Generator", Icon: FileText, tone: "from-violet-500 to-fuchsia-500" },
  { label: "Coding", count: 14, agent: "Coding Evaluator", Icon: Code2, tone: "from-fuchsia-500 to-pink-500" },
  { label: "Tech-1", count: 8, agent: "Arjun", Icon: Cpu, tone: "from-pink-500 to-rose-500" },
  { label: "Tech-2", count: 4, agent: "Vikram", Icon: Server, tone: "from-rose-500 to-orange-500" },
  { label: "HR", count: 3, agent: "Ananya", Icon: Heart, tone: "from-orange-500 to-amber-500" },
  { label: "Offered", count: 2, agent: "Offer Generator", Icon: FileSignature, tone: "from-amber-500 to-yellow-500" },
  { label: "Hired", count: 1, agent: "Onboarding", Icon: PartyPopper, tone: "from-emerald-500 to-teal-500" },
];

export function HeroFunnelDiagram({ className }: { className?: string }) {
  const reduce = useReducedMotion();

  return (
    <div
      className={cn(
        "relative isolate w-full max-w-[460px] mx-auto",
        className,
      )}
    >
      {/* Background gradient halo */}
      <div
        aria-hidden
        className="absolute -inset-12 -z-10 bg-[radial-gradient(60%_60%_at_50%_30%,hsl(var(--primary)/0.18),transparent_70%)]"
      />
      <div
        aria-hidden
        className="absolute inset-0 -z-10 rounded-3xl bg-gradient-to-br from-primary/[0.04] to-accent/[0.04] border border-border/60"
      />

      {/* Window chrome */}
      <div className="flex items-center gap-1.5 px-4 pt-4">
        <span className="h-2.5 w-2.5 rounded-full bg-rose-400/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-amber-400/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/70" />
        <span className="ml-3 text-[11px] font-mono text-muted-foreground">hirejays · live pipeline</span>
        <span className="ml-auto inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-medium text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300">
          <span className="relative flex h-1.5 w-1.5">
            <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
            <span className="relative h-1.5 w-1.5 rounded-full bg-emerald-500" />
          </span>
          live
        </span>
      </div>

      <div className="relative px-4 py-5 space-y-1.5">
        {STAGES.map((s, i) => {
          const widthPct = 100 - i * 11; // narrows as it descends
          return (
            <motion.div
              key={s.label}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{
                duration: 0.55,
                delay: 0.18 + i * 0.07,
                ease: [0.22, 1, 0.36, 1],
              }}
              style={{ width: `${widthPct}%`, marginLeft: `${(100 - widthPct) / 2}%` }}
              className={cn(
                "relative flex items-center gap-3 rounded-xl border border-border/70 bg-card/80 backdrop-blur",
                "px-3 py-2.5 shadow-soft",
              )}
            >
              <div
                className={cn(
                  "grid h-7 w-7 place-items-center rounded-lg bg-gradient-to-br text-white shrink-0",
                  s.tone,
                )}
              >
                <s.Icon className="h-3.5 w-3.5" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-[11px] font-semibold leading-tight">{s.label}</div>
                <div className="text-[10px] text-muted-foreground truncate leading-tight">{s.agent}</div>
              </div>
              <div className="flex items-baseline gap-1 font-display tabular-nums">
                <span className="text-base font-bold">
                  <AnimatedCounter value={s.count} durationMs={1000 + i * 70} />
                </span>
                <span className="text-[10px] text-muted-foreground">cand</span>
              </div>

              {/* Connector dots between rows */}
              {i < STAGES.length - 1 && !reduce && (
                <motion.span
                  aria-hidden
                  initial={{ opacity: 0 }}
                  animate={{ opacity: [0, 1, 0] }}
                  transition={{
                    duration: 1.6,
                    repeat: Infinity,
                    delay: i * 0.25,
                  }}
                  className="absolute -bottom-2 left-1/2 -translate-x-1/2 h-1.5 w-1.5 rounded-full bg-primary"
                />
              )}
            </motion.div>
          );
        })}

        {/* Bottom badge */}
        <motion.div
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.18 + STAGES.length * 0.07 + 0.1 }}
          className="mt-2 flex items-center justify-between rounded-lg bg-muted/60 px-3 py-2 text-[11px]"
        >
          <span className="text-muted-foreground">avg time-to-hire</span>
          <span className="font-display font-bold">
            <AnimatedCounter value={18} suffix=" days" durationMs={1300} />
          </span>
        </motion.div>
      </div>
    </div>
  );
}
