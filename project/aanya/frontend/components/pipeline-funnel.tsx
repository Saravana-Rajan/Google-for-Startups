"use client";

import { cn } from "@/lib/utils";
import { PIPELINE_STAGES, pipelineCounts, type PipelineStage } from "@/lib/mock-data";

interface PipelineFunnelProps {
  counts?: Partial<Record<PipelineStage, number>>;
  className?: string;
}

export function PipelineFunnel({ counts = pipelineCounts, className }: PipelineFunnelProps) {
  const max = Math.max(...PIPELINE_STAGES.map((s) => counts[s] ?? 0), 1);

  return (
    <div className={cn("flex flex-col gap-2", className)} role="list" aria-label="Hiring pipeline funnel">
      {PIPELINE_STAGES.map((stage, idx) => {
        const count = counts[stage] ?? 0;
        const widthPct = Math.max((count / max) * 100, 8);
        const isTerminal = stage === "Hired";

        return (
          <div
            key={stage}
            role="listitem"
            className="group flex items-center gap-3"
          >
            <div className="w-20 shrink-0 text-xs font-medium text-muted-foreground">
              {stage}
            </div>
            <div className="relative flex-1 h-9 rounded-md bg-muted/50 overflow-hidden">
              <div
                className={cn(
                  "absolute inset-y-0 left-0 flex items-center justify-end px-3 text-xs font-semibold text-primary-foreground transition-all duration-500 group-hover:brightness-110",
                  isTerminal ? "bg-emerald-600" : "bg-primary"
                )}
                style={{ width: `${widthPct}%`, opacity: 0.9 - idx * 0.08 }}
              >
                <span className="tabular-nums">{count}</span>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
