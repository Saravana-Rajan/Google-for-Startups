/**
 * @fileoverview Pipeline funnel — horizontal bar list with width proportional
 * to candidate count. Each stage gets an agent icon, animated count, percentage
 * vs the top of funnel, and a colour that transitions from indigo (top) to
 * coral (offer/hire). Bars grow from zero on mount via framer-motion.
 */
"use client";

import type * as React from "react";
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
import { PIPELINE_STAGES, pipelineCounts, type PipelineStage } from "@/lib/mock-data";
import { AnimatedCounter } from "@/components/animated-counter";

interface PipelineFunnelProps {
  counts?: Partial<Record<PipelineStage, number>>;
  className?: string;
}

const stageMeta: Record<
  PipelineStage,
  { label: string; icon: React.ComponentType<{ className?: string }>; agent: string }
> = {
  Sourced: { label: "Sourced", icon: Search, agent: "Sourcer" },
  MCQ: { label: "MCQ", icon: FileText, agent: "MCQ Generator" },
  Coding: { label: "Coding", icon: Code2, agent: "Coding Evaluator" },
  Tech1: { label: "Tech-1", icon: Cpu, agent: "Arjun" },
  Tech2: { label: "Tech-2", icon: Server, agent: "Vikram" },
  HR: { label: "HR", icon: Heart, agent: "Ananya" },
  Offered: { label: "Offered", icon: FileSignature, agent: "Offer Generator" },
  Hired: { label: "Hired", icon: PartyPopper, agent: "Onboarding" },
};

// Brand blue → amber gradient stops along the 8 stages — mirrors the brand
// gradient (primary #1447e6 → accent #fe9a00) so the funnel reads as one
// continuous flow, not eight unrelated colors.
function stageColor(idx: number, total: number): { from: string; to: string } {
  const palette = [
    { from: "from-blue-700", to: "to-blue-800" },         // Sourced
    { from: "from-blue-600", to: "to-blue-700" },         // MCQ
    { from: "from-blue-500", to: "to-blue-600" },         // Coding
    { from: "from-cyan-500", to: "to-blue-500" },         // Tech1
    { from: "from-teal-500", to: "to-cyan-500" },         // Tech2
    { from: "from-emerald-500", to: "to-teal-500" },      // HR
    { from: "from-amber-500", to: "to-orange-500" },      // Offered
    { from: "from-orange-500", to: "to-amber-400" },      // Hired
  ];
  return palette[Math.min(idx, palette.length - 1)] ?? palette[total - 1];
}

export function PipelineFunnel({ counts = pipelineCounts, className }: PipelineFunnelProps) {
  const reduce = useReducedMotion();
  const top = counts[PIPELINE_STAGES[0]] ?? 1;
  const max = Math.max(...PIPELINE_STAGES.map((s) => counts[s] ?? 0), 1);

  return (
    <div
      className={cn("flex flex-col gap-2.5", className)}
      role="list"
      aria-label="Hiring pipeline funnel"
    >
      {PIPELINE_STAGES.map((stage, idx) => {
        const count = counts[stage] ?? 0;
        const widthPct = Math.max((count / max) * 100, 6);
        const conversion = top ? Math.round((count / top) * 100) : 0;
        const meta = stageMeta[stage];
        const Icon = meta.icon;
        const palette = stageColor(idx, PIPELINE_STAGES.length);

        return (
          <div
            key={stage}
            role="listitem"
            className="group grid grid-cols-[120px_1fr_64px] items-center gap-3"
          >
            {/* Stage label + icon */}
            <div className="flex items-center gap-2 min-w-0">
              <div
                className={cn(
                  "grid h-7 w-7 place-items-center rounded-md bg-gradient-to-br text-white shrink-0",
                  palette.from,
                  palette.to,
                )}
              >
                <Icon className="h-3.5 w-3.5" />
              </div>
              <div className="min-w-0">
                <div className="text-xs font-semibold leading-tight truncate">{meta.label}</div>
                <div className="text-[10px] text-muted-foreground truncate">{meta.agent}</div>
              </div>
            </div>

            {/* Bar */}
            <div className="relative h-9 rounded-lg bg-muted/60 overflow-hidden">
              <motion.div
                initial={{ width: reduce ? `${widthPct}%` : 0, opacity: reduce ? 1 : 0.7 }}
                animate={{ width: `${widthPct}%`, opacity: 1 }}
                transition={{
                  duration: 0.9,
                  delay: 0.1 + idx * 0.06,
                  ease: [0.22, 1, 0.36, 1],
                }}
                className={cn(
                  "absolute inset-y-0 left-0 flex items-center justify-end pr-3 rounded-lg",
                  "bg-gradient-to-r text-white text-xs font-semibold",
                  palette.from,
                  palette.to,
                  "shadow-soft",
                )}
              >
                <span className="tabular-nums">
                  <AnimatedCounter value={count} durationMs={900 + idx * 60} />
                </span>
              </motion.div>
            </div>

            {/* Conversion % vs top of funnel */}
            <div className="text-right text-xs tabular-nums text-muted-foreground">
              {conversion}%
            </div>
          </div>
        );
      })}
    </div>
  );
}
