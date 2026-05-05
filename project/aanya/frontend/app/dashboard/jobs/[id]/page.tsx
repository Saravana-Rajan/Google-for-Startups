"use client";

import { use } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  MapPin,
  Users,
  Calendar,
  Briefcase,
  Loader2,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScoreBadge } from "@/components/score-badge";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useCandidates, useJob } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import {
  candidates as mockCandidates,
  mockCandidatesAsApi,
  mockJobsAsApi,
} from "@/lib/mock-data";
import type { ApplicationStage, Candidate, Job, JobStatusApi } from "@/lib/types";

const KANBAN_STAGES: ApplicationStage[] = [
  "Sourced",
  "MCQ",
  "Coding",
  "Tech1",
  "Tech2",
  "HR",
];

const statusVariant: Record<
  JobStatusApi,
  "success" | "warning" | "secondary" | "outline"
> = {
  open: "success",
  paused: "warning",
  closed: "secondary",
  draft: "outline",
};

const statusLabel: Record<JobStatusApi, string> = {
  open: "Open",
  paused: "Paused",
  closed: "Closed",
  draft: "Draft",
};

function formatRangeLpa(min: number, max: number): string {
  const fmt = (n: number) => (Number.isInteger(n) ? n.toString() : n.toFixed(1));
  return `₹${fmt(min)}–${fmt(max)} LPA`;
}

/**
 * Pseudo-stage assignment for candidates returned by the candidates endpoint
 * that don't carry an Application object yet (mock fallback path). Maps the
 * legacy mock-data status onto an ApplicationStage value.
 */
const ALL_APPLICATION_STAGES: readonly ApplicationStage[] = [
  "Sourced",
  "Screened",
  "MCQ",
  "Coding",
  "Tech1",
  "Tech2",
  "HR",
  "Offered",
  "Hired",
  "Rejected",
  "Withdrawn",
];

function isApplicationStage(value: string): value is ApplicationStage {
  return (ALL_APPLICATION_STAGES as readonly string[]).includes(value);
}

function inferStage(candidateId: string): ApplicationStage {
  const c = mockCandidates.find((x) => x.id === candidateId);
  if (!c) return "Sourced";
  return isApplicationStage(c.status) ? c.status : "Sourced";
}

export default function JobDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);

  const jobQ = useJob(id);
  const candidatesQ = useCandidates(id);

  const apiUnreachable =
    (jobQ.error instanceof ApiError && (jobQ.error.status === 0 || jobQ.error.status >= 500)) ||
    (candidatesQ.error instanceof ApiError && (candidatesQ.error.status === 0 || candidatesQ.error.status >= 500));

  const fallbackJob: Job | undefined = apiUnreachable
    ? mockJobsAsApi().find((j) => j.id === id)
    : undefined;
  const job = jobQ.data ?? fallbackJob;

  const candList: Candidate[] =
    candidatesQ.data ?? (apiUnreachable ? mockCandidatesAsApi(id) : []);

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

  return (
    <div className="space-y-6 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      <Button asChild variant="ghost" size="sm" className="gap-1.5 -ml-2">
        <Link href="/dashboard/jobs">
          <ArrowLeft className="h-4 w-4" /> Back to jobs
        </Link>
      </Button>

      <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
        <div className="min-w-0">
          <div className="text-xs text-muted-foreground mb-1">{job.id}</div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
            {job.title}
          </h1>
          <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <Briefcase className="h-3.5 w-3.5" />
              {job.role}
              {job.seniority ? ` · ${job.seniority}` : ""}
            </span>
            <span className="flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5" /> {job.location}
              {job.remote_policy ? ` · ${job.remote_policy}` : ""}
            </span>
            <span className="flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5" />
              {job.experience_years_min}–{job.experience_years_max} yrs
            </span>
            <span className="flex items-center gap-1.5">
              <Users className="h-3.5 w-3.5" /> {candList.length} candidate
              {candList.length === 1 ? "" : "s"}
            </span>
          </div>
        </div>
        <div className="flex flex-col items-end gap-2">
          <Badge variant={statusVariant[job.status]}>
            {statusLabel[job.status]}
          </Badge>
          <span className="text-sm font-semibold">
            {formatRangeLpa(job.salary_min_lpa, job.salary_max_lpa)}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Refined JD */}
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle>Refined Job Description</CardTitle>
            <p className="text-xs text-muted-foreground mt-1">
              Polished by HireJays from your initial draft
            </p>
          </CardHeader>
          <CardContent>
            {job.refined_jd?.raw_markdown ? (
              <article className="prose prose-sm dark:prose-invert max-w-none whitespace-pre-wrap text-sm leading-relaxed">
                {job.refined_jd.raw_markdown}
              </article>
            ) : job.description ? (
              <article className="prose prose-sm dark:prose-invert max-w-none whitespace-pre-wrap text-sm leading-relaxed">
                {job.description}
              </article>
            ) : (
              <p className="text-sm text-muted-foreground">
                The JD Refiner agent will produce a polished description shortly.
              </p>
            )}

            {(job.required_skills.length > 0 ||
              job.preferred_skills.length > 0) && (
              <div className="mt-5 space-y-3">
                {job.required_skills.length > 0 && (
                  <SkillList label="Required" items={job.required_skills} required />
                )}
                {job.preferred_skills.length > 0 && (
                  <SkillList label="Preferred" items={job.preferred_skills} />
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Kanban pipeline */}
        <div className="lg:col-span-2">
          <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide mb-3">
            Candidate Pipeline
          </h2>
          {candidatesQ.isLoading && !candidatesQ.data ? (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" /> Loading candidates…
            </div>
          ) : (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
              {KANBAN_STAGES.map((stage) => {
                const stageCandidates = candList.filter(
                  (c) => inferStage(c.id) === stage
                );
                return (
                  <div
                    key={stage}
                    className="rounded-lg border bg-muted/30 p-3 min-h-[280px]"
                  >
                    <div className="flex items-center justify-between mb-3">
                      <h3 className="text-xs font-semibold">{stage}</h3>
                      <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
                        {stageCandidates.length}
                      </Badge>
                    </div>
                    <div className="space-y-2">
                      {stageCandidates.map((c) => {
                        const score =
                          mockCandidates.find((x) => x.id === c.id)?.score ?? 70;
                        return (
                          <Link
                            key={c.id}
                            href={`/dashboard/candidates/${c.id}`}
                            className="block rounded-md border bg-card p-2.5 text-xs shadow-sm hover:border-primary/50 hover:shadow transition-all"
                          >
                            <div className="flex items-start justify-between gap-2 mb-1">
                              <span className="font-medium truncate">{c.name}</span>
                              <ScoreBadge score={score} />
                            </div>
                            <div className="text-[11px] text-muted-foreground truncate">
                              {c.current_company ?? c.email}
                            </div>
                          </Link>
                        );
                      })}
                      {stageCandidates.length === 0 && (
                        <div className="text-[11px] text-muted-foreground/60 text-center py-6">
                          Empty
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

function SkillList({
  label,
  items,
  required,
}: {
  label: string;
  items: string[];
  required?: boolean;
}) {
  return (
    <div>
      <h4 className="text-[11px] uppercase tracking-wide font-semibold text-muted-foreground mb-1.5">
        {label}
      </h4>
      <div className="flex flex-wrap gap-1.5">
        {items.map((s) => (
          <span
            key={s}
            className={`inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium ${
              required
                ? "bg-primary/10 text-primary"
                : "bg-muted text-foreground/70"
            }`}
          >
            {s}
          </span>
        ))}
      </div>
    </div>
  );
}
