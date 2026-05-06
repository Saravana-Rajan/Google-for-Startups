/**
 * @fileoverview Job detail — premium two-column ATS layout.
 *
 * Left (35%): Refined JD card with role description, required/preferred skill
 *             chips, qualifications, salary, location, perks, and primary
 *             role-management actions (Edit / Pause / Close).
 * Right (65%): Pipeline kanban with 6 columns (Sourced → MCQ → Coding → Tech-1
 *             → Tech-2 → HR → Offered) plus an Offered column for celebration.
 *             Each column has a coloured top border, count, and candidate
 *             cards revealing quick actions on hover.
 * Above pipeline: 5 metric pills (avg time in stage, avg score, drop-off rate,
 *                 time-to-first-interview, days-to-fill estimate).
 */
"use client";

import { use, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  MapPin,
  Users,
  Calendar,
  Briefcase,
  Loader2,
  Pause,
  Pencil,
  XOctagon,
  Clock,
  Activity,
  TrendingDown,
  Hourglass,
  Target,
  Eye,
  ChevronRight,
  X,
  Linkedin,
  Mail,
  Github,
  Globe,
} from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScoreBadge } from "@/components/score-badge";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useCandidates, useJob } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import {
  candidates as mockCandidates,
  mockExtendedCandidatesAsApi,
  mockJobsAsApi,
} from "@/lib/mock-data";
import type { ApplicationStage, Candidate, Job, JobStatusApi, CandidateSource } from "@/lib/types";
import { cn, initials } from "@/lib/utils";

const KANBAN_STAGES: ApplicationStage[] = [
  "Sourced", "MCQ", "Coding", "Tech1", "Tech2", "HR", "Offered",
];

const STAGE_BORDER: Record<ApplicationStage | string, string> = {
  Sourced: "border-t-blue-500",
  MCQ: "border-t-cyan-500",
  Coding: "border-t-teal-500",
  Tech1: "border-t-emerald-500",
  Tech2: "border-t-amber-500",
  HR: "border-t-orange-500",
  Offered: "border-t-rose-500",
};

const SOURCE_ICON: Record<CandidateSource, React.ComponentType<{ className?: string }>> = {
  LinkedIn: Linkedin,
  Naukri: Globe,
  GitHub: Github,
  Email: Mail,
  Referral: Users,
  Internal: Users,
  "Career Site": Globe,
};

const statusVariant: Record<JobStatusApi, "success" | "warning" | "secondary" | "outline"> = {
  open: "success", paused: "warning", closed: "secondary", draft: "outline",
};
const statusLabel: Record<JobStatusApi, string> = {
  open: "Open", paused: "Paused", closed: "Closed", draft: "Draft",
};

function formatRangeLpa(min: number, max: number): string {
  const fmt = (n: number) => (Number.isInteger(n) ? n.toString() : n.toFixed(1));
  return `₹${fmt(min)}–${fmt(max)} LPA`;
}

const ALL_APPLICATION_STAGES: readonly ApplicationStage[] = [
  "Sourced", "Screened", "MCQ", "Coding", "Tech1", "Tech2", "HR",
  "Offered", "Hired", "Rejected", "Withdrawn",
];
function isApplicationStage(value: string): value is ApplicationStage {
  return (ALL_APPLICATION_STAGES as readonly string[]).includes(value);
}
function inferStage(candidateId: string): ApplicationStage {
  const c = mockCandidates.find((x) => x.id === candidateId);
  if (!c) return "Sourced";
  return isApplicationStage(c.status) ? c.status : "Sourced";
}

export default function JobDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);

  const jobQ = useJob(id);
  const candidatesQ = useCandidates(id);

  const apiUnreachable =
    (jobQ.error instanceof ApiError && (jobQ.error.status === 0 || jobQ.error.status >= 500)) ||
    (candidatesQ.error instanceof ApiError && (candidatesQ.error.status === 0 || candidatesQ.error.status >= 500));

  const fallbackJob: Job | undefined = mockJobsAsApi().find((j) => j.id === id);
  const job = jobQ.data ?? (apiUnreachable ? fallbackJob : fallbackJob);

  const candList: Candidate[] =
    (candidatesQ.data && candidatesQ.data.length > 0
      ? candidatesQ.data
      : mockExtendedCandidatesAsApi(id));

  const [paused, setPaused] = useState<boolean>(job?.status === "paused");

  if (jobQ.isLoading && !job) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin" /> Loading job…
      </div>
    );
  }

  if (!job) {
    return (
      <div className="space-y-4">
        <ApiStatusBanner show={apiUnreachable} />
        <Card>
          <CardContent className="p-12 text-center">
            <p className="text-sm text-muted-foreground">
              Job <span className="font-mono">{id}</span> was not found.
            </p>
            <Button asChild variant="outline" className="mt-4">
              <Link href="/dashboard/jobs">Back to jobs</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Synthetic metrics (would come from /api/jobs/{id}/analytics in prod)
  const total = candList.length || job.candidate_count;
  const totalAdvanced = candList.filter((c) =>
    ["Tech1", "Tech2", "HR", "Offered"].includes(inferStage(c.id))
  ).length;
  const avgScore = Math.round(
    candList.reduce((sum, c) => sum + (mockCandidates.find((x) => x.id === c.id)?.score ?? 70), 0) /
      Math.max(candList.length, 1),
  );
  const dropoff = total > 0 ? Math.round(((total - totalAdvanced) / total) * 100) : 0;

  const metrics = [
    { icon: Clock, label: "Avg time / stage", value: "1.8d", tone: "text-sky-600" },
    { icon: Activity, label: "Avg score", value: `${avgScore}/100`, tone: "text-emerald-600" },
    { icon: TrendingDown, label: "Drop-off rate", value: `${dropoff}%`, tone: "text-rose-600" },
    { icon: Hourglass, label: "Time → 1st interview", value: "4.2d", tone: "text-amber-600" },
    { icon: Target, label: "Days-to-fill (est.)", value: "21d", tone: "text-violet-600" },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      <Button asChild variant="ghost" size="sm" className="gap-1.5 -ml-2">
        <Link href="/dashboard/jobs">
          <ArrowLeft className="h-4 w-4" /> Back to jobs
        </Link>
      </Button>

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
        <div className="min-w-0">
          <div className="text-xs text-muted-foreground mb-1 font-mono uppercase tracking-wider">{job.id}</div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">{job.title}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <Briefcase className="h-3.5 w-3.5" />
              {job.role}{job.seniority ? ` · ${job.seniority}` : ""}
            </span>
            <span className="flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5" /> {job.location}{job.remote_policy ? ` · ${job.remote_policy}` : ""}
            </span>
            <span className="flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5" /> {job.experience_years_min}–{job.experience_years_max} yrs
            </span>
            <span className="flex items-center gap-1.5">
              <Users className="h-3.5 w-3.5" /> {candList.length} candidates
            </span>
          </div>
        </div>
        <div className="flex flex-col items-end gap-2">
          <Badge variant={statusVariant[paused ? "paused" : job.status]}>
            {statusLabel[paused ? "paused" : job.status]}
          </Badge>
          <span className="text-base font-semibold tabular-nums">
            {formatRangeLpa(job.salary_min_lpa, job.salary_max_lpa)}
          </span>
        </div>
      </div>

      {/* Metric pills */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
        {metrics.map((m, i) => {
          const Icon = m.icon;
          return (
            <motion.div
              key={m.label}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.32, delay: i * 0.04 }}
              className="rounded-xl border border-border/70 bg-card px-3 py-2.5 hover:border-border transition-colors"
            >
              <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-muted-foreground">
                <Icon className={cn("h-3 w-3", m.tone)} /> {m.label}
              </div>
              <div className="font-display text-xl font-bold mt-0.5 tabular-nums">{m.value}</div>
            </motion.div>
          );
        })}
      </div>

      {/* Two-column layout: JD on left (35%), Kanban on right (65%) */}
      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,35fr)_minmax(0,65fr)] gap-6">
        {/* Refined JD column */}
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <CardTitle className="text-base">Refined JD</CardTitle>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Polished by HireJays from your draft
                  </p>
                </div>
                <Button variant="ghost" size="sm" className="gap-1.5 text-xs">
                  <Pencil className="h-3.5 w-3.5" /> Edit
                </Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {(job.refined_jd?.summary || job.refined_jd?.raw_markdown || job.description) && (
                <div>
                  <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1.5">
                    Role description
                  </div>
                  <p className="text-sm leading-relaxed text-foreground/90 line-clamp-[12]">
                    {job.refined_jd?.summary ||
                      job.description ||
                      job.refined_jd?.raw_markdown}
                  </p>
                </div>
              )}

              {job.required_skills.length > 0 && (
                <ChipBlock label="Required skills" items={job.required_skills} variant="primary" />
              )}
              {job.preferred_skills.length > 0 && (
                <ChipBlock label="Preferred skills" items={job.preferred_skills} variant="muted" />
              )}

              <KvBlock>
                <Kv label="Salary range" value={formatRangeLpa(job.salary_min_lpa, job.salary_max_lpa)} />
                <Kv label="Location" value={job.location} />
                <Kv label="Remote" value={job.remote_policy ?? "—"} />
                <Kv label="Type" value={job.employment_type} />
                <Kv label="Experience" value={`${job.experience_years_min}–${job.experience_years_max} yrs`} />
                <Kv label="Seniority" value={job.seniority ?? "—"} />
              </KvBlock>

              <div className="pt-3 border-t border-border/70 space-y-2">
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full gap-1.5"
                  onClick={() => {
                    setPaused((p) => !p);
                    toast.success(paused ? "Hiring resumed" : "Hiring paused — sourcing on hold");
                  }}
                >
                  <Pause className="h-3.5 w-3.5" />
                  {paused ? "Resume hiring" : "Pause hiring"}
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full gap-1.5 text-rose-600 hover:text-rose-700"
                  onClick={() => toast.success("Role closed — final candidates notified")}
                >
                  <XOctagon className="h-3.5 w-3.5" /> Close role
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Kanban column */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">
              Candidate Pipeline
            </h2>
            <Button asChild variant="ghost" size="sm" className="gap-1.5 text-xs">
              <Link href={`/dashboard/candidates`}>
                View all <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </div>
          {candidatesQ.isLoading && !candidatesQ.data ? (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" /> Loading candidates…
            </div>
          ) : (
            <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-7 gap-2.5">
              {KANBAN_STAGES.map((stage) => {
                const stageCandidates = candList.filter((c) => inferStage(c.id) === stage);
                return (
                  <div
                    key={stage}
                    className={cn(
                      "rounded-xl border border-border/70 bg-muted/20 p-2.5 min-h-[320px] border-t-2",
                      STAGE_BORDER[stage],
                    )}
                  >
                    <div className="flex items-center justify-between mb-2.5 px-1">
                      <h3 className="text-xs font-semibold tracking-tight">{stage}</h3>
                      <Badge variant="secondary" className="text-[10px] px-1.5 py-0 tabular-nums">
                        {stageCandidates.length}
                      </Badge>
                    </div>
                    <div className="space-y-2">
                      {stageCandidates.map((c, i) => {
                        const legacy = mockCandidates.find((x) => x.id === c.id);
                        const score = legacy?.score ?? 70;
                        const SourceIcon = SOURCE_ICON[c.source] ?? Globe;
                        const timeInStage = `${(i % 3) + 1}d`;
                        return (
                          <motion.div
                            key={c.id}
                            initial={{ opacity: 0, y: 6 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.28, delay: i * 0.03 }}
                          >
                            <Link
                              href={`/dashboard/candidates/${c.id}`}
                              className="group block rounded-lg border border-border/70 bg-card p-2 text-xs hover:border-primary/40 hover:shadow-elevated transition-all"
                            >
                              <div className="flex items-start justify-between gap-1 mb-1">
                                <div className="flex items-center gap-1.5 min-w-0">
                                  <div className="grid h-5 w-5 place-items-center rounded-full bg-gradient-to-br from-primary/30 to-accent/30 text-[8px] font-bold shrink-0 ring-1 ring-background">
                                    {initials(c.name)}
                                  </div>
                                  <span className="font-medium truncate">{c.name}</span>
                                </div>
                                <ScoreBadge score={score} />
                              </div>
                              <div className="flex items-center justify-between gap-1 text-[10px] text-muted-foreground">
                                <span className="inline-flex items-center gap-1 truncate">
                                  <SourceIcon className="h-2.5 w-2.5" />
                                  <span className="truncate">{c.current_company ?? c.source}</span>
                                </span>
                                <span className="tabular-nums shrink-0">{timeInStage}</span>
                              </div>
                              <div className="mt-1.5 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                <button
                                  type="button"
                                  className="flex-1 rounded-md bg-muted/60 hover:bg-muted py-0.5 text-[10px] font-medium inline-flex items-center justify-center gap-1"
                                  onClick={(e) => {
                                    e.preventDefault();
                                    toast.success(`${c.name} advanced to next stage`);
                                  }}
                                >
                                  <ChevronRight className="h-2.5 w-2.5" /> Advance
                                </button>
                                <button
                                  type="button"
                                  className="rounded-md bg-muted/60 hover:bg-rose-100 hover:text-rose-700 dark:hover:bg-rose-900/30 px-1.5 py-0.5"
                                  onClick={(e) => {
                                    e.preventDefault();
                                    toast.error(`${c.name} rejected`);
                                  }}
                                  aria-label={`Reject ${c.name}`}
                                >
                                  <X className="h-2.5 w-2.5" />
                                </button>
                                <button
                                  type="button"
                                  className="rounded-md bg-muted/60 hover:bg-muted px-1.5 py-0.5"
                                  aria-label={`View ${c.name}`}
                                >
                                  <Eye className="h-2.5 w-2.5" />
                                </button>
                              </div>
                            </Link>
                          </motion.div>
                        );
                      })}
                      {stageCandidates.length === 0 && (
                        <div className="text-[10px] text-muted-foreground/50 text-center py-6 italic">
                          —
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Helpers --------------------------------------------------------------------
function ChipBlock({
  label, items, variant = "muted",
}: { label: string; items: string[]; variant?: "primary" | "muted" }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1.5">
        {label}
      </div>
      <div className="flex flex-wrap gap-1.5">
        {items.map((s) => (
          <span
            key={s}
            className={cn(
              "inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium",
              variant === "primary"
                ? "bg-primary/10 text-primary"
                : "bg-muted text-foreground/70",
            )}
          >
            {s}
          </span>
        ))}
      </div>
    </div>
  );
}

function KvBlock({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-2 gap-x-3 gap-y-2 rounded-lg bg-muted/40 p-3">
      {children}
    </div>
  );
}

function Kv({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className="text-sm font-medium mt-0.5 truncate">{value}</div>
    </div>
  );
}
