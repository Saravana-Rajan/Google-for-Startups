/**
 * @fileoverview Recruiter overview hub — premium dashboard.
 *
 * Sections (top → bottom):
 *  1. Header (date + 15 agents online indicator)
 *  2. Four metric cards with sparkline + delta + clickable drill-down
 *  3. Pipeline funnel (interactive — clicking a stage navigates to filtered
 *     candidates) + Today's queue (action items)
 *  4. Live agent activity (streaming feed updates every 5s)
 *  5. Active jobs snapshot (horizontal scroll)
 *  6. AI insights (3 recommendation cards)
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  Briefcase, Users, TrendingUp, Clock, Loader2, ArrowUpRight, ArrowDownRight,
  Sparkles, AlertCircle, ShieldAlert, MessageSquare, ChevronRight,
  Lightbulb, TrendingDown, MapPin, BarChart3,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { PipelineFunnel } from "@/components/pipeline-funnel";
import { AgentAvatar } from "@/components/agent-avatar";
import { Sparkline } from "@/components/sparkline";
import { AnimatedCounter } from "@/components/animated-counter";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  mockDashboardSummary, todaysQueue, aiInsights, liveEventTemplates,
  seedAgentEvents, jobs as mockJobs, mockJobsAsApi,
  type PipelineStage, type AgentEvent, type AgentName,
} from "@/lib/mock-data";
import { useDashboardSummary, useJobs } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import type { DashboardSummary, Job, JobStatusApi } from "@/lib/types";
import { cn } from "@/lib/utils";

const PIPELINE_KEYS: PipelineStage[] = [
  "Sourced", "MCQ", "Coding", "Tech1", "Tech2", "HR", "Offered", "Hired",
];

const SPARKS = {
  jobs: [3, 4, 4, 5, 4, 6, 7],
  candidates: [62, 71, 80, 88, 96, 102, 107],
  hires: [1, 1, 2, 2, 3, 3, 4],
  days: [25, 24, 22, 21, 20, 19, 18],
} as const;

const queueIcons = {
  feedback: MessageSquare, "offer-expiring": Clock,
  "cheat-flag": ShieldAlert, approval: AlertCircle,
} as const;

const insightTone = {
  warning: { ring: "border-amber-300 dark:border-amber-800", bg: "bg-amber-50/60 dark:bg-amber-950/20", icon: "text-amber-600", iconC: TrendingDown },
  info: { ring: "border-sky-300 dark:border-sky-800", bg: "bg-sky-50/60 dark:bg-sky-950/20", icon: "text-sky-600", iconC: Lightbulb },
  success: { ring: "border-emerald-300 dark:border-emerald-800", bg: "bg-emerald-50/60 dark:bg-emerald-950/20", icon: "text-emerald-600", iconC: TrendingUp },
} as const;

const statusVariant: Record<JobStatusApi, "success" | "warning" | "secondary" | "outline"> = {
  open: "success", paused: "warning", closed: "secondary", draft: "outline",
};

export default function DashboardOverviewPage() {
  const { data, error, isLoading } = useDashboardSummary();
  const jobsQ = useJobs();

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);
  const summary: DashboardSummary | undefined =
    data ?? (apiUnreachable ? mockDashboardSummary() : mockDashboardSummary());

  const fromApi = jobsQ.data ?? [];
  const allJobs: Job[] = fromApi.length > 0 ? fromApi : mockJobsAsApi();
  const activeJobs = allJobs.filter((j) => j.status === "open").slice(0, 6);

  // Live agent activity streaming feed
  const [events, setEvents] = React.useState<AgentEvent[]>(seedAgentEvents);
  React.useEffect(() => {
    const interval = setInterval(() => {
      const t = liveEventTemplates[Math.floor(Math.random() * liveEventTemplates.length)];
      setEvents((prev) => [
        { id: `live-${Date.now()}`, agent: t.agent, to: t.to, message: t.message, ts: "Just now" },
        ...prev.slice(0, 11),
      ]);
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const metrics = summary
    ? [
        { label: "Active Jobs", value: summary.active_jobs, delta: "+2", deltaLabel: "this week", trend: "up" as const, icon: Briefcase, spark: SPARKS.jobs, href: "/dashboard/jobs" },
        { label: "Candidates in Pipeline", value: summary.candidates_in_pipeline, delta: "+18", deltaLabel: "this week", trend: "up" as const, icon: Users, spark: SPARKS.candidates, href: "/dashboard/candidates" },
        { label: "Hires This Month", value: summary.hires_this_month, delta: "+1", deltaLabel: "vs last month", trend: "up" as const, icon: TrendingUp, spark: SPARKS.hires, href: "/dashboard/insights" },
        { label: "Avg Days-to-Hire", value: summary.avg_days_to_hire, delta: "−3d", deltaLabel: "improving", trend: "down" as const, icon: Clock, spark: SPARKS.days, href: "/dashboard/insights" },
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
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-2 text-xs text-muted-foreground">
            <span className="relative flex h-2 w-2">
              <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
              <span className="relative h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            15 agents online
          </span>
          <Button asChild size="sm" className="gap-1.5">
            <Link href="/dashboard/jobs/new"><Sparkles className="h-3.5 w-3.5" /> New Job</Link>
          </Button>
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
                <Link href={m.href} className="block focus:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-xl">
                  <Card className="relative overflow-hidden border-border/70 hover:border-primary/40 hover:-translate-y-0.5 transition-all duration-200">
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
                        <Sparkline data={[...m.spark]} trend={m.trend} width={72} height={22} />
                      </div>
                      <div className="mt-3 flex items-baseline gap-3">
                        <span className="font-display text-3xl font-bold tabular-nums tracking-tight">
                          <AnimatedCounter value={m.value} durationMs={1100 + i * 80} />
                        </span>
                        <span
                          className={cn(
                            "inline-flex items-center gap-0.5 text-xs font-medium tabular-nums",
                            trendIsGood ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400",
                          )}
                        >
                          <TrendIcon className="h-3 w-3" />
                          {m.delta}
                        </span>
                      </div>
                      <div className="mt-0.5 text-[11px] text-muted-foreground">{m.deltaLabel}</div>
                    </CardContent>
                  </Card>
                </Link>
              </motion.div>
            );
          })}
        </div>
      )}

      {/* Pipeline + Today's queue */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card className="lg:col-span-2 border-border/70">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="font-display text-base">Pipeline funnel</CardTitle>
                <CardDescription className="text-xs">
                  Click a stage to drill into candidates
                </CardDescription>
              </div>
              <Badge variant="outline" className="text-[10px]">Last 30 days</Badge>
            </div>
          </CardHeader>
          <CardContent>
            <PipelineFunnel counts={funnelCounts} />
          </CardContent>
        </Card>

        {/* Today's queue */}
        <Card className="border-border/70">
          <CardHeader className="pb-3">
            <CardTitle className="font-display text-base flex items-center gap-2">
              Today's queue
              <Badge variant="warning" className="text-[10px]">
                {todaysQueue.filter((q) => q.urgent).length} urgent
              </Badge>
            </CardTitle>
            <CardDescription className="text-xs">
              Items waiting for your action
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2">
              {todaysQueue.map((q, i) => {
                const Icon = queueIcons[q.type];
                return (
                  <motion.li
                    key={q.id}
                    initial={{ opacity: 0, x: 6 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.32, delay: 0.1 + i * 0.04 }}
                  >
                    <Link
                      href={q.href}
                      className={cn(
                        "group flex items-start gap-2.5 rounded-lg border p-2.5 hover:border-primary/40 hover:bg-muted/30 transition-all",
                        q.urgent ? "border-amber-300/70 dark:border-amber-800/60 bg-amber-50/30 dark:bg-amber-950/10" : "border-border/70",
                      )}
                    >
                      <div className={cn(
                        "grid h-7 w-7 place-items-center rounded-md shrink-0",
                        q.urgent ? "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300" : "bg-muted text-muted-foreground",
                      )}>
                        <Icon className="h-3.5 w-3.5" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="text-xs font-medium leading-snug truncate group-hover:text-primary transition-colors">
                          {q.title}
                        </div>
                        <div className="text-[11px] text-muted-foreground truncate mt-0.5">
                          {q.subtitle}
                        </div>
                      </div>
                      <ChevronRight className="h-3.5 w-3.5 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity mt-2" />
                    </Link>
                  </motion.li>
                );
              })}
            </ul>
          </CardContent>
        </Card>
      </div>

      {/* Live agent activity */}
      <Card className="border-border/70">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="font-display text-base flex items-center gap-2">
                Live agent activity
                <span className="relative flex h-2 w-2">
                  <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
                  <span className="relative h-2 w-2 rounded-full bg-emerald-500" />
                </span>
              </CardTitle>
              <CardDescription className="text-xs">
                Real-time event stream — new events arrive every few seconds
              </CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm" className="gap-1.5 text-xs">
              <Link href="/dashboard/agents">
                Open agent console <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <ol className="space-y-2.5 max-h-[360px] overflow-auto">
            <AnimatePresence initial={false}>
              {events.map((e) => (
                <motion.li
                  key={e.id}
                  layout
                  initial={{ opacity: 0, y: -6, height: 0 }}
                  animate={{ opacity: 1, y: 0, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.28 }}
                  className="flex gap-2.5 items-start rounded-md hover:bg-muted/30 px-2 py-1.5 -mx-2 transition-colors"
                >
                  <AgentAvatar name={e.agent as AgentName} size="sm" />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="text-[11px] font-semibold uppercase tracking-wide">
                        {e.agent}
                        {e.to && (
                          <>
                            {" "}
                            <span className="text-muted-foreground">→</span>{" "}
                            <span className="text-muted-foreground">{e.to}</span>
                          </>
                        )}
                      </span>
                      <span className="text-[10px] text-muted-foreground tabular-nums shrink-0">{e.ts}</span>
                    </div>
                    <p className="text-[13px] leading-snug text-foreground/90 mt-0.5">{e.message}</p>
                  </div>
                </motion.li>
              ))}
            </AnimatePresence>
          </ol>
        </CardContent>
      </Card>

      {/* Active jobs snapshot */}
      <Card className="border-border/70">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="font-display text-base">Active jobs snapshot</CardTitle>
              <CardDescription className="text-xs">{activeJobs.length} open roles</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm" className="gap-1.5 text-xs">
              <Link href="/dashboard/jobs">
                View all <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex gap-3 overflow-x-auto -mx-2 px-2 pb-1">
            {activeJobs.map((j, i) => (
              <motion.div
                key={j.id}
                initial={{ opacity: 0, x: 8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.3, delay: i * 0.04 }}
                className="shrink-0 w-[260px]"
              >
                <Link
                  href={`/dashboard/jobs/${j.id}`}
                  className="block rounded-xl border border-border/70 hover:border-primary/40 hover:-translate-y-0.5 transition-all p-3"
                >
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <div className="min-w-0">
                      <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{j.id}</div>
                      <div className="text-sm font-semibold text-primary truncate">{j.title}</div>
                    </div>
                    <Badge variant={statusVariant[j.status]} className="text-[10px]">{j.status}</Badge>
                  </div>
                  <div className="text-[11px] text-muted-foreground flex items-center gap-1 truncate mb-2">
                    <MapPin className="h-3 w-3 shrink-0" /> {j.location}
                  </div>
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-muted-foreground tabular-nums">
                      <Users className="h-3 w-3 inline mr-1" /> {j.candidate_count}
                    </span>
                    <span className="font-semibold tabular-nums">
                      ₹{j.salary_min_lpa}-{j.salary_max_lpa} LPA
                    </span>
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* AI insights */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <h2 className="font-display text-base font-semibold">AI insights</h2>
            <Sparkles className="h-4 w-4 text-primary" />
          </div>
          <Button asChild variant="ghost" size="sm" className="gap-1.5 text-xs">
            <Link href="/dashboard/insights">
              Full analytics <BarChart3 className="h-3.5 w-3.5" />
            </Link>
          </Button>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {aiInsights.map((ins, i) => {
            const tone = insightTone[ins.tone];
            const Icon = tone.iconC;
            return (
              <motion.div
                key={ins.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.34, delay: 0.1 + i * 0.06 }}
              >
                <Card className={cn("border", tone.ring, tone.bg)}>
                  <CardContent className="p-4">
                    <div className="flex items-start gap-2 mb-1.5">
                      <div className={cn("grid h-7 w-7 place-items-center rounded-md bg-background/60", tone.icon)}>
                        <Icon className="h-3.5 w-3.5" />
                      </div>
                      <h3 className="text-sm font-semibold leading-snug">{ins.title}</h3>
                    </div>
                    <p className="text-xs text-muted-foreground leading-relaxed mt-1">{ins.body}</p>
                    {ins.cta && (
                      <Button asChild variant="link" size="sm" className="px-0 h-auto mt-2 text-xs gap-0.5">
                        <Link href={ins.cta.href}>
                          {ins.cta.label} <ChevronRight className="h-3 w-3" />
                        </Link>
                      </Button>
                    )}
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
