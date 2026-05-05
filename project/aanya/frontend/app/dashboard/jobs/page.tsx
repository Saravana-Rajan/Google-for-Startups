"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Plus, MapPin, Users, Calendar, Loader2 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useJobs } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import { mockJobsAsApi } from "@/lib/mock-data";
import type { Job, JobStatusApi } from "@/lib/types";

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

export default function JobsListPage() {
  const { data, error, isLoading } = useJobs();
  const [search, setSearch] = useState("");

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);
  const jobs: Job[] = data ?? (apiUnreachable ? mockJobsAsApi() : []);

  const filtered = useMemo(() => {
    if (!search.trim()) return jobs;
    const q = search.toLowerCase();
    return jobs.filter(
      (j) =>
        j.title.toLowerCase().includes(q) ||
        j.role?.toLowerCase().includes(q) ||
        j.location.toLowerCase().includes(q)
    );
  }, [jobs, search]);

  const openCount = jobs.filter((j) => j.status === "open").length;

  return (
    <div className="space-y-6 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">Jobs</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {openCount} open · {jobs.length} total
          </p>
        </div>
        <div className="flex gap-2">
          <Input
            placeholder="Search jobs…"
            className="w-full sm:w-64"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            aria-label="Search jobs"
          />
          <Button asChild className="gap-1.5">
            <Link href="/dashboard/jobs/new">
              <Plus className="h-4 w-4" /> New Job
            </Link>
          </Button>
        </div>
      </div>

      {isLoading && !data && (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading jobs…
        </div>
      )}

      {filtered.length === 0 && !isLoading && (
        <Card>
          <CardContent className="p-12 text-center space-y-3">
            <p className="text-sm text-muted-foreground">
              No jobs yet. Kick off your hiring pipeline by creating one.
            </p>
            <Button asChild>
              <Link href="/dashboard/jobs/new">
                <Plus className="h-4 w-4" /> Create your first job
              </Link>
            </Button>
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filtered.map((job) => (
          <Link
            key={job.id}
            href={`/dashboard/jobs/${job.id}`}
            className="block focus:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-lg"
          >
            <Card className="h-full hover:border-primary/40 transition-colors">
              <CardContent className="p-5">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-xs text-muted-foreground mb-1">
                      {job.id}
                    </div>
                    <h3 className="font-semibold truncate">{job.title}</h3>
                    <div className="text-sm text-muted-foreground mt-0.5 truncate">
                      {job.company ?? job.role}
                    </div>
                  </div>
                  <Badge variant={statusVariant[job.status]}>
                    {statusLabel[job.status]}
                  </Badge>
                </div>

                <div className="mt-4 grid grid-cols-2 gap-2 text-xs text-muted-foreground">
                  <div className="flex items-center gap-1.5">
                    <MapPin className="h-3.5 w-3.5" /> {job.location}
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Users className="h-3.5 w-3.5" /> {job.candidate_count}{" "}
                    candidate{job.candidate_count === 1 ? "" : "s"}
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Calendar className="h-3.5 w-3.5" />
                    {job.experience_years_min}–{job.experience_years_max} yrs
                  </div>
                  <div className="font-medium text-foreground">
                    {formatRangeLpa(job.salary_min_lpa, job.salary_max_lpa)}
                  </div>
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
