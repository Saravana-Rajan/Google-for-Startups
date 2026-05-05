/**
 * @fileoverview Recruiter dashboard — Linear-style dense layout. Four metric
 * cards with mini-sparklines and animated counters at the top. Below, a
 * pipeline funnel on the left and a chronological agent activity feed on
 * the right with staggered entry animations.
 */
"use client";

import { motion } from "framer-motion";
import {
  Briefcase,
  Users,
  TrendingUp,
  Clock,
  Loader2,
  ArrowUpRight,
  ArrowDownRight,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { PipelineFunnel } from "@/components/pipeline-funnel";
import { AgentAvatar } from "@/components/agent-avatar";
import { Sparkline } from "@/components/sparkline";
import { AnimatedCounter } from "@/components/animated-counter";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { Badge } from "@/components/ui/badge";
import {
  mockDashboardSummary,
  recentActivity,
  type PipelineStage,
} from "@/lib/mock-data";
import { useDashboardSummary } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import type { DashboardSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

const PIPELINE_KEYS: PipelineStage[] = [
  "Sourced",
  "MCQ",
  "Coding",
  "Tech1",
  "Tech2",
  "HR",
  "Offered",
  "Hired",
];

// Pre-baked sparkline trend lines for the four metrics. Real implementation
// would pull these from the API timeseries endpoint.
const SPARKS = {
  jobs: [3, 4, 4, 5, 4, 6, 7],
  candidates: [62, 71, 80, 88, 96, 102, 107],
  hires: [1, 1, 2, 2, 3, 3, 4],
  days: [25, 24, 22, 21, 20, 19, 18],
} as const;

export default function DashboardOverviewPage() {
  const { data, error, isLoading } = useDashboardSummary();

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);
  const summary: DashboardSummary | undefined =
    data ?? (apiUnreachable ? mockDashboardSummary() : undefined);

  const metrics = summary
    ? [
        {
          label: "Active Jobs",
          value: summary.active_jobs,
          delta: "+2",
          deltaLabel: "this week",
          trend: "up" as const,
          icon: Briefcase,
          spark: SPARKS.jobs,
        },
        {
          label: "Candidates in Pipeline",
          value: summary.candidates_in_pipeline,
          delta: "+18",
          deltaLabel: "this week",
          trend: "up" as const,
          icon: Users,
          spark: SPARKS.candidates,
        },
        {
          label: "Hires This Month",
          value: summary.hires_this_month,
          delta: "+1",
          deltaLabel: "vs last month",
          trend: "up" as const,
          icon: TrendingUp,
          spark: SPARKS.hires,
        },
        {
          label: "Avg Days-to-Hire",
          value: summary.avg_days_to_hire,
          delta: "−3d",
          deltaLabel: "improving",
          trend: "down" as const,
          icon: Clock,
          spark: SPARKS.days,
        },
      ]
    : [];

  const funnelCounts: Partial<Record<PipelineStage, number>> = summary
    ? PIPELINE_KEYS.reduce<Partial<Record<PipelineStage, number>>>((acc, k) => {
        const v = summary.pipeline_counts[k as keyof typeof summary.pipeline_counts];
        if (typeof v === "number") acc[k] = v;
        return acc;
      }, {})
    : {};

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
              Hiring overview
            </h1>
            <ApiStatusBanner show={apiUnreachable} />
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Tuesday, 5 May 2026 — your agents have been busy. Here's the briefing.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <span className="relative flex h-2 w-2">
            <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
            <span className="relative h-2 w-2 rounded-full bg-emerald-500" />
          </span>
          15 agents online
        </div>
      </div>

      {/* Metrics grid */}
      {isLoading && !summary ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading dashboard…
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {metrics.map((m, i) => {
            const Icon = m.icon;
            const TrendIcon = m.trend === "up" ? ArrowUpRight : ArrowDownRight;
            const trendIsGood =
              (m.trend === "up" && m.label !== "Avg Days-to-Hire") ||
              (m.trend === "down" && m.label === "Avg Days-to-Hire");
            return (
              <motion.div
                key={m.label}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: i * 0.06, ease: [0.22, 1, 0.36, 1] }}
              >
                <Card className="relative overflow-hidden border-border/70 hover:border-border transition-colors">
                  <CardContent className="p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <div className="grid h-7 w-7 place-items-center rounded-md bg-primary/10 text-primary">
                          <Icon className="h-3.5 w-3.5" />
                        </div>
                        <CardDescription className="text-xs font-medium text-muted-foreground">
                          {m.label}
                        </CardDescription>
                      </div>
                      <Sparkline
                        data={[...m.spark]}
                        trend={m.trend}
                        width={72}
                        height={22}
                      />
                    </div>
                    <div className="mt-3 flex items-baseline gap-3">
                      <span className="font-display text-3xl font-bold tabular-nums tracking-tight">
                        <AnimatedCounter value={m.value} durationMs={1100 + i * 80} />
                      </span>
                      <span
                        className={cn(
                          "inline-flex items-center gap-0.5 text-xs font-medium tabular-nums",
                          trendIsGood
                            ? "text-emerald-600 dark:text-emerald-400"
                            : "text-rose-600 dark:text-rose-400",
                        )}
                      >
                        <TrendIcon className="h-3 w-3" />
                        {m.delta}
                      </span>
                    </div>
                    <div className="mt-0.5 text-[11px] text-muted-foreground">
                      {m.deltaLabel}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>
      )}

      {/* Pipeline + Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card className="lg:col-span-2 border-border/70">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="font-display text-base">Pipeline funnel</CardTitle>
                <CardDescription className="text-xs">
                  Live counts across all open jobs
                </CardDescription>
              </div>
              <Badge variant="outline" className="text-[10px]">
                Last 30 days
              </Badge>
            </div>
          </CardHeader>
          <CardContent>
            <PipelineFunnel counts={funnelCounts} />
          </CardContent>
        </Card>

        <Card className="border-border/70">
          <CardHeader className="pb-3">
            <CardTitle className="font-display text-base">Activity</CardTitle>
            <CardDescription className="text-xs">
              Last 24 hours — attributed to agents
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ol className="space-y-3.5">
              {recentActivity.map((a, i) => (
                <motion.li
                  key={a.id}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{
                    duration: 0.36,
                    delay: 0.15 + i * 0.04,
                    ease: [0.22, 1, 0.36, 1],
                  }}
                  className="flex gap-2.5"
                >
                  <AgentAvatar name={a.agent} size="sm" />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                        {a.agent}
                      </span>
                      <span className="text-[10px] text-muted-foreground shrink-0 tabular-nums">
                        {a.timestamp}
                      </span>
                    </div>
                    <p className="text-[13px] leading-snug text-foreground/90 mt-0.5">
                      {a.message}
                    </p>
                  </div>
                </motion.li>
              ))}
            </ol>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
