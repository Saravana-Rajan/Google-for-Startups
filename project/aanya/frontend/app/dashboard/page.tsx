"use client";

import {
  ArrowDownRight,
  ArrowUpRight,
  Briefcase,
  Users,
  TrendingUp,
  Clock,
  Loader2,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { PipelineFunnel } from "@/components/pipeline-funnel";
import { AgentAvatar } from "@/components/agent-avatar";
import { ApiStatusBanner } from "@/components/api-status-banner";
import {
  mockDashboardSummary,
  recentActivity,
  type PipelineStage,
} from "@/lib/mock-data";
import { useDashboardSummary } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import type { DashboardSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

const metricIcons = [Briefcase, Users, TrendingUp, Clock];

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

export default function DashboardOverviewPage() {
  const { data, error, isLoading } = useDashboardSummary();

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);
  const summary: DashboardSummary | undefined =
    data ?? (apiUnreachable ? mockDashboardSummary() : undefined);

  const metrics = summary
    ? [
        { label: "Active Jobs", value: summary.active_jobs, delta: "+2 this week", trend: "up" as const },
        {
          label: "Candidates in Pipeline",
          value: summary.candidates_in_pipeline,
          delta: "+18 this week",
          trend: "up" as const,
        },
        {
          label: "Hires This Month",
          value: summary.hires_this_month,
          delta: "+1 vs last month",
          trend: "up" as const,
        },
        {
          label: "Avg Days-to-Hire",
          value: summary.avg_days_to_hire,
          delta: "−3 days",
          trend: "down" as const,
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
    <div className="space-y-8 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      {/* Header */}
      <div>
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
          Hiring Overview
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Tuesday, 05/05/2026 — your agents have been busy. Here&apos;s what
          happened.
        </p>
      </div>

      {/* Metrics grid */}
      {isLoading && !summary ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading dashboard…
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {metrics.map((m, i) => {
            const Icon = metricIcons[i];
            const TrendIcon = m.trend === "up" ? ArrowUpRight : ArrowDownRight;
            return (
              <Card key={m.label}>
                <CardHeader className="flex-row items-center justify-between space-y-0 pb-2">
                  <CardDescription className="text-sm font-medium text-muted-foreground">
                    {m.label}
                  </CardDescription>
                  <div className="grid h-8 w-8 place-items-center rounded-md bg-primary/10 text-primary">
                    <Icon className="h-4 w-4" />
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold tabular-nums">
                    {m.value}
                  </div>
                  <div
                    className={cn(
                      "mt-1 flex items-center gap-1 text-xs font-medium",
                      "text-emerald-600 dark:text-emerald-400"
                    )}
                  >
                    <TrendIcon className="h-3 w-3" />
                    {m.delta}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Pipeline + Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Pipeline Funnel</CardTitle>
            <CardDescription>Live counts across all open jobs</CardDescription>
          </CardHeader>
          <CardContent>
            <PipelineFunnel counts={funnelCounts} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Activity</CardTitle>
            <CardDescription>Last 24 hours, attributed to agents</CardDescription>
          </CardHeader>
          <CardContent>
            <ol className="space-y-4">
              {recentActivity.map((a) => (
                <li key={a.id} className="flex gap-3">
                  <AgentAvatar name={a.agent} />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="text-xs font-semibold">{a.agent}</span>
                      <span className="text-[11px] text-muted-foreground shrink-0">
                        {a.timestamp}
                      </span>
                    </div>
                    <p className="text-sm leading-snug text-foreground/90">
                      {a.message}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
