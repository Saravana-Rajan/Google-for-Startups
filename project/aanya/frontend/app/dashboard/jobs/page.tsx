/**
 * @fileoverview Jobs list — premium ATS-style index. Top toolbar (search,
 * status filter, location filter, sort, "+ New Job"), card grid with rich
 * candidate-pipeline breakdown, hover lift, recruiter avatar, and a
 * delightful empty state. Falls back to mock data when the backend has no
 * jobs yet so the demo always feels "alive".
 */
"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Plus,
  MapPin,
  Calendar,
  Loader2,
  Search,
  Briefcase,
  ArrowUpDown,
  Sparkles,
  Building2,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useJobs } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import { mockJobsAsApi, allCandidates } from "@/lib/mock-data";
import type { Job, JobStatusApi } from "@/lib/types";
import { cn } from "@/lib/utils";

function formatRangeLpa(min: number, max: number): string {
  const fmt = (n: number) => (Number.isInteger(n) ? n.toString() : n.toFixed(1));
  return `₹${fmt(min)}–${fmt(max)} LPA`;
}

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

const statusBorder: Record<JobStatusApi, string> = {
  open: "border-t-emerald-500",
  paused: "border-t-amber-500",
  closed: "border-t-slate-400",
  draft: "border-t-violet-500",
};

type SortKey = "newest" | "candidates" | "salary";
type StatusFilter = "all" | JobStatusApi;
type LocationFilter = string;

// Synthetic recruiter assigned to the role — avatar shown on each card.
const RECRUITERS = [
  { id: "rm", name: "Ravi Menon", initials: "RM", color: "from-indigo-500 to-blue-600" },
  { id: "an", name: "Anjana Pillai", initials: "AP", color: "from-fuchsia-500 to-pink-600" },
  { id: "kv", name: "Kiran Vasudevan", initials: "KV", color: "from-emerald-500 to-teal-600" },
];

function recruiterFor(jobId: string) {
  const i = jobId.charCodeAt(jobId.length - 1) % RECRUITERS.length;
  return RECRUITERS[i];
}

function daysSince(dateStr: string): number {
  const d = new Date(dateStr);
  if (Number.isNaN(d.getTime())) return 0;
  return Math.max(0, Math.floor((Date.now() - d.getTime()) / (1000 * 60 * 60 * 24)));
}

function pipelineBreakdownFor(jobId: string) {
  const inJob = allCandidates.filter((c) => c.jobId === jobId);
  return {
    sourced: inJob.length,
    interview: inJob.filter((c) => ["Tech1", "Tech2", "HR"].includes(c.status)).length,
    offered: inJob.filter((c) => c.status === "Offered").length,
  };
}

export default function JobsListPage() {
  const { data, error, isLoading } = useJobs();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [locationFilter, setLocationFilter] = useState<LocationFilter>("all");
  const [sort, setSort] = useState<SortKey>("newest");

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);
  // If backend returns empty list, fall back to mock (demo-friendly).
  const fromApi = data ?? [];
  const jobs: Job[] = fromApi.length > 0 ? fromApi : mockJobsAsApi();

  const allLocations = useMemo(() => {
    const set = new Set<string>();
    jobs.forEach((j) => set.add(j.location.split("(")[0]?.trim() ?? j.location));
    return Array.from(set).sort();
  }, [jobs]);

  const filtered = useMemo(() => {
    let xs = jobs;
    if (statusFilter !== "all") xs = xs.filter((j) => j.status === statusFilter);
    if (locationFilter !== "all") {
      xs = xs.filter((j) => j.location.toLowerCase().includes(locationFilter.toLowerCase()));
    }
    if (search.trim()) {
      const q = search.toLowerCase();
      xs = xs.filter(
        (j) =>
          j.title.toLowerCase().includes(q) ||
          j.role?.toLowerCase().includes(q) ||
          j.location.toLowerCase().includes(q) ||
          (j.company ?? "").toLowerCase().includes(q),
      );
    }
    if (sort === "newest") {
      xs = [...xs].sort((a, b) => (a.created_at < b.created_at ? 1 : -1));
    } else if (sort === "candidates") {
      xs = [...xs].sort((a, b) => b.candidate_count - a.candidate_count);
    } else if (sort === "salary") {
      xs = [...xs].sort((a, b) => b.salary_max_lpa - a.salary_max_lpa);
    }
    return xs;
  }, [jobs, search, statusFilter, locationFilter, sort]);

  const openCount = jobs.filter((j) => j.status === "open").length;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
              Jobs
            </h1>
            <ApiStatusBanner show={apiUnreachable} />
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            {openCount} open · {jobs.length} total · {filtered.length} shown
          </p>
        </div>
        <Button asChild className="gap-1.5">
          <Link href="/dashboard/jobs/new">
            <Plus className="h-4 w-4" /> New Job
          </Link>
        </Button>
      </div>

      {/* Toolbar */}
      <Card>
        <CardContent className="flex flex-wrap items-center gap-2 p-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search by title, role, company, location…"
              className="pl-8"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              aria-label="Search jobs"
            />
          </div>
          <Select value={statusFilter} onValueChange={(v) => setStatusFilter(v as StatusFilter)}>
            <SelectTrigger className="w-[140px]" aria-label="Filter by status">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All status</SelectItem>
              <SelectItem value="open">Open</SelectItem>
              <SelectItem value="paused">Paused</SelectItem>
              <SelectItem value="closed">Closed</SelectItem>
              <SelectItem value="draft">Draft</SelectItem>
            </SelectContent>
          </Select>
          <Select value={locationFilter} onValueChange={setLocationFilter}>
            <SelectTrigger className="w-[170px]" aria-label="Filter by location">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All locations</SelectItem>
              {allLocations.map((l) => (
                <SelectItem key={l} value={l}>
                  {l}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={sort} onValueChange={(v) => setSort(v as SortKey)}>
            <SelectTrigger className="w-[160px]" aria-label="Sort">
              <span className="flex items-center gap-1.5">
                <ArrowUpDown className="h-3.5 w-3.5" />
                <SelectValue />
              </span>
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="newest">Newest first</SelectItem>
              <SelectItem value="candidates">Most candidates</SelectItem>
              <SelectItem value="salary">Highest salary</SelectItem>
            </SelectContent>
          </Select>
        </CardContent>
      </Card>

      {isLoading && fromApi.length === 0 && (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading jobs…
        </div>
      )}

      {filtered.length === 0 && !isLoading && (
        <Card>
          <CardContent className="p-12 text-center">
            <div className="mx-auto mb-4 grid h-16 w-16 place-items-center rounded-2xl bg-gradient-to-br from-primary/15 to-accent/20 text-primary">
              <Briefcase className="h-7 w-7" />
            </div>
            <h3 className="font-display text-lg font-semibold mb-1">
              {jobs.length === 0 ? "No jobs yet" : "No matching jobs"}
            </h3>
            <p className="text-sm text-muted-foreground max-w-sm mx-auto">
              {jobs.length === 0
                ? "Post your first JD and HireJays will start sourcing candidates from LinkedIn, Naukri, GitHub, and Email within minutes."
                : "Try clearing filters or search terms to find what you’re looking for."}
            </p>
            <Button asChild className="mt-5 gap-1.5">
              <Link href="/dashboard/jobs/new">
                <Sparkles className="h-4 w-4" />
                {jobs.length === 0 ? "Post your first JD" : "Create new job"}
              </Link>
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Card grid */}
      {filtered.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((job, i) => {
            const recruiter = recruiterFor(job.id);
            const breakdown = pipelineBreakdownFor(job.id);
            const days = daysSince(job.created_at);
            return (
              <motion.div
                key={job.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.34, delay: Math.min(i, 8) * 0.04, ease: [0.22, 1, 0.36, 1] }}
              >
                <Link
                  href={`/dashboard/jobs/${job.id}`}
                  className="block focus:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-xl"
                >
                  <Card
                    className={cn(
                      "h-full border-t-2 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-elevated",
                      statusBorder[job.status],
                    )}
                  >
                    <CardContent className="p-5">
                      <div className="flex items-start justify-between gap-3 mb-3">
                        <div className="min-w-0 flex-1">
                          <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                            {job.id}
                          </div>
                          <h3 className="font-display text-lg font-semibold text-primary leading-tight mt-0.5 truncate">
                            {job.title}
                          </h3>
                          <div className="text-xs text-muted-foreground mt-1 flex items-center gap-1.5 truncate">
                            <Building2 className="h-3 w-3 shrink-0" />
                            <span className="truncate">{job.company ?? job.role}</span>
                          </div>
                        </div>
                        <Badge variant={statusVariant[job.status]} className="shrink-0">
                          {statusLabel[job.status]}
                        </Badge>
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground mb-4">
                        <div className="flex items-center gap-1.5 truncate">
                          <MapPin className="h-3.5 w-3.5 shrink-0" />
                          <span className="truncate">{job.location}</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Briefcase className="h-3.5 w-3.5 shrink-0" />
                          {job.employment_type}
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Calendar className="h-3.5 w-3.5 shrink-0" />
                          {job.experience_years_min}–{job.experience_years_max} yrs
                        </div>
                        <div className="font-semibold text-foreground tabular-nums">
                          {formatRangeLpa(job.salary_min_lpa, job.salary_max_lpa)}
                        </div>
                      </div>

                      {/* Pipeline mini-breakdown */}
                      <div className="rounded-lg bg-muted/40 px-3 py-2 mb-3">
                        <div className="flex items-center justify-between text-[11px] text-muted-foreground tabular-nums">
                          <span>
                            <span className="font-semibold text-foreground">
                              {breakdown.sourced || job.candidate_count}
                            </span>{" "}
                            sourced
                          </span>
                          <span>·</span>
                          <span>
                            <span className="font-semibold text-foreground">
                              {breakdown.interview}
                            </span>{" "}
                            in interview
                          </span>
                          <span>·</span>
                          <span>
                            <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                              {breakdown.offered}
                            </span>{" "}
                            offered
                          </span>
                        </div>
                      </div>

                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <div
                            className={cn(
                              "grid h-6 w-6 place-items-center rounded-full bg-gradient-to-br text-white text-[9px] font-bold ring-2 ring-background shadow-soft",
                              recruiter.color,
                            )}
                          >
                            {recruiter.initials}
                          </div>
                          <span className="text-[11px] text-muted-foreground">
                            {recruiter.name}
                          </span>
                        </div>
                        <span className="text-[11px] text-muted-foreground tabular-nums">
                          {days === 0 ? "today" : `${days}d ago`}
                        </span>
                      </div>
                    </CardContent>
                  </Card>
                </Link>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}
