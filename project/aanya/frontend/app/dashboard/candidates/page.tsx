/**
 * @fileoverview Candidates roster — premium ATS table with search, multi-filter
 * (job, source, status, score range), sortable column headers, sticky header,
 * row-level quick actions on hover, and pagination (50/page). Falls back to
 * the extended mock candidate set so the table is always populated for the
 * demo.
 */
"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Search, Filter, Download, Loader2, ChevronUp, ChevronDown, ChevronLeft, ChevronRight,
  MoreHorizontal, Eye, MessageSquare, X as XIcon, Check, Linkedin, Github, Mail, Globe, Users,
} from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table";
import { Card, CardContent } from "@/components/ui/card";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger, DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import { ScoreBadge } from "@/components/score-badge";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useCandidates } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import {
  allCandidates as legacyAllCandidates,
  mockExtendedCandidatesAsApi,
  jobs as mockJobs,
} from "@/lib/mock-data";
import type { Candidate, CandidateSource } from "@/lib/types";
import { cn, formatINR, initials } from "@/lib/utils";
import { toast } from "sonner";

const SOURCE_ICON: Record<CandidateSource, React.ComponentType<{ className?: string }>> = {
  LinkedIn: Linkedin, Naukri: Globe, GitHub: Github, Email: Mail,
  Referral: Users, Internal: Users, "Career Site": Globe,
};

function legacyForId(id: string) {
  return legacyAllCandidates.find((c) => c.id === id);
}

function statusTone(stage?: string) {
  if (!stage) return "secondary" as const;
  if (stage === "Hired" || stage === "Offered") return "success" as const;
  if (stage === "Rejected" || stage === "Withdrawn") return "destructive" as const;
  if (stage === "HR" || stage === "Tech2") return "info" as const;
  if (stage === "Tech1") return "info" as const;
  return "secondary" as const;
}

type SortKey = "name" | "score" | "exp" | "expected" | "applied";
type SortDir = "asc" | "desc";

const PAGE_SIZE = 50;

export default function CandidatesPage() {
  const { data, error, isLoading } = useCandidates();
  const [search, setSearch] = useState("");
  const [jobFilter, setJobFilter] = useState<string>("all");
  const [sourceFilter, setSourceFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [scoreMin, setScoreMin] = useState<number>(0);
  const [sortKey, setSortKey] = useState<SortKey>("score");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [page, setPage] = useState<number>(1);

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);
  // Always fall back to extended set so the demo table is dense.
  const fromApi = data ?? [];
  const candidates: Candidate[] =
    fromApi.length > 0 ? fromApi : mockExtendedCandidatesAsApi();

  const allSources = useMemo(() => {
    const set = new Set<string>();
    candidates.forEach((c) => set.add(c.source));
    return Array.from(set).sort();
  }, [candidates]);

  const allStatuses = useMemo(() => {
    const set = new Set<string>();
    legacyAllCandidates.forEach((c) => set.add(c.status));
    return Array.from(set).sort();
  }, []);

  const filtered = useMemo(() => {
    let xs = candidates;
    if (jobFilter !== "all") {
      const allowed = new Set(legacyAllCandidates.filter((c) => c.jobId === jobFilter).map((c) => c.id));
      xs = xs.filter((c) => allowed.has(c.id));
    }
    if (sourceFilter !== "all") xs = xs.filter((c) => c.source === sourceFilter);
    if (statusFilter !== "all") {
      xs = xs.filter((c) => (legacyForId(c.id)?.status ?? "Sourced") === statusFilter);
    }
    if (scoreMin > 0) xs = xs.filter((c) => (legacyForId(c.id)?.score ?? 70) >= scoreMin);
    if (search.trim()) {
      const q = search.toLowerCase();
      xs = xs.filter((c) =>
        c.name.toLowerCase().includes(q) ||
        c.email.toLowerCase().includes(q) ||
        (c.current_company ?? "").toLowerCase().includes(q),
      );
    }
    xs = [...xs].sort((a, b) => {
      const la = legacyForId(a.id);
      const lb = legacyForId(b.id);
      let av: number | string = 0;
      let bv: number | string = 0;
      if (sortKey === "name") { av = a.name; bv = b.name; }
      if (sortKey === "score") { av = la?.score ?? 70; bv = lb?.score ?? 70; }
      if (sortKey === "exp") { av = a.experience_years; bv = b.experience_years; }
      if (sortKey === "expected") { av = a.expected_lpa ?? 0; bv = b.expected_lpa ?? 0; }
      if (sortKey === "applied") { av = la?.appliedOn ?? ""; bv = lb?.appliedOn ?? ""; }
      const dir = sortDir === "asc" ? 1 : -1;
      if (typeof av === "string" && typeof bv === "string") return av.localeCompare(bv) * dir;
      return ((av as number) - (bv as number)) * dir;
    });
    return xs;
  }, [candidates, search, jobFilter, sourceFilter, statusFilter, scoreMin, sortKey, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const pageRows = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const toggleSort = (key: SortKey) => {
    if (key === sortKey) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortKey(key); setSortDir("desc"); }
    setPage(1);
  };

  const clearFilters = () => {
    setSearch(""); setJobFilter("all"); setSourceFilter("all"); setStatusFilter("all"); setScoreMin(0); setPage(1);
  };

  const activeFilterCount =
    (search ? 1 : 0) + (jobFilter !== "all" ? 1 : 0) + (sourceFilter !== "all" ? 1 : 0) +
    (statusFilter !== "all" ? 1 : 0) + (scoreMin > 0 ? 1 : 0);

  return (
    <div className="space-y-6 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">Candidates</h1>
          <p className="text-sm text-muted-foreground mt-1 tabular-nums">
            {candidates.length} total · {filtered.length} matching
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" className="gap-1.5" onClick={() => toast.success("Exported to CSV")}>
            <Download className="h-4 w-4" /> Export
          </Button>
        </div>
      </div>

      {/* Filter bar */}
      <Card>
        <CardContent className="p-3">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                className="pl-8" placeholder="Search by name, email, company…"
                value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }}
                aria-label="Search candidates"
              />
            </div>
            <Select value={jobFilter} onValueChange={(v) => { setJobFilter(v); setPage(1); }}>
              <SelectTrigger className="w-[180px]" aria-label="Filter by job"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All jobs</SelectItem>
                {mockJobs.map((j) => (<SelectItem key={j.id} value={j.id}>{j.title}</SelectItem>))}
              </SelectContent>
            </Select>
            <Select value={sourceFilter} onValueChange={(v) => { setSourceFilter(v); setPage(1); }}>
              <SelectTrigger className="w-[140px]" aria-label="Filter by source"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All sources</SelectItem>
                {allSources.map((s) => (<SelectItem key={s} value={s}>{s}</SelectItem>))}
              </SelectContent>
            </Select>
            <Select value={statusFilter} onValueChange={(v) => { setStatusFilter(v); setPage(1); }}>
              <SelectTrigger className="w-[140px]" aria-label="Filter by status"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                {allStatuses.map((s) => (<SelectItem key={s} value={s}>{s}</SelectItem>))}
              </SelectContent>
            </Select>
            {activeFilterCount > 0 && (
              <Button variant="ghost" size="sm" onClick={clearFilters} className="gap-1.5 text-xs">
                <XIcon className="h-3.5 w-3.5" /> Clear ({activeFilterCount})
              </Button>
            )}
          </div>
          {/* Score slider */}
          <div className="mt-3 flex items-center gap-3">
            <Filter className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="text-[11px] text-muted-foreground whitespace-nowrap">Min score</span>
            <input
              type="range" min={0} max={95} step={5} value={scoreMin}
              onChange={(e) => { setScoreMin(Number(e.target.value)); setPage(1); }}
              className="flex-1 max-w-xs accent-primary" aria-label="Minimum score"
            />
            <span className="text-xs font-semibold tabular-nums w-8">{scoreMin}</span>
          </div>
        </CardContent>
      </Card>

      {isLoading && fromApi.length === 0 && (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading candidates…
        </div>
      )}

      {/* Table */}
      <Card>
        <CardContent className="p-0">
          <div className="relative max-h-[640px] overflow-auto">
            <Table>
              <TableHeader className="sticky top-0 z-10 bg-card border-b">
                <TableRow className="hover:bg-transparent">
                  <SortableHead label="Candidate" k="name" sortKey={sortKey} sortDir={sortDir} toggle={toggleSort} />
                  <TableHead className="text-xs">Source</TableHead>
                  <TableHead className="text-xs">Role</TableHead>
                  <SortableHead label="Match" k="score" sortKey={sortKey} sortDir={sortDir} toggle={toggleSort} className="w-[160px]" />
                  <TableHead className="text-xs">Stage</TableHead>
                  <SortableHead label="Exp" k="exp" sortKey={sortKey} sortDir={sortDir} toggle={toggleSort} />
                  <SortableHead label="Expected" k="expected" sortKey={sortKey} sortDir={sortDir} toggle={toggleSort} />
                  <SortableHead label="Applied" k="applied" sortKey={sortKey} sortDir={sortDir} toggle={toggleSort} />
                  <TableHead className="text-xs w-[60px]" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {pageRows.map((c, i) => {
                  const legacy = legacyForId(c.id);
                  const score = legacy?.score ?? 70;
                  const SourceIcon = SOURCE_ICON[c.source] ?? Globe;
                  return (
                    <motion.tr
                      key={c.id}
                      initial={{ opacity: 0, y: 4 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.18, delay: Math.min(i, 12) * 0.015 }}
                      className="group border-b transition-colors hover:bg-muted/40"
                    >
                      <TableCell>
                        <Link href={`/dashboard/candidates/${c.id}`} className="flex items-center gap-2.5">
                          <div className="grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-primary/30 to-accent/30 text-[11px] font-bold ring-2 ring-background shadow-soft">
                            {initials(c.name)}
                          </div>
                          <div className="min-w-0">
                            <div className="font-medium truncate group-hover:text-primary transition-colors">{c.name}</div>
                            <div className="text-[11px] text-muted-foreground truncate">
                              {c.current_company ?? "—"}{c.current_location ? ` · ${c.current_location}` : ""}
                            </div>
                          </div>
                        </Link>
                      </TableCell>
                      <TableCell>
                        <span className="inline-flex items-center gap-1 text-xs">
                          <SourceIcon className="h-3 w-3 text-muted-foreground" />
                          {c.source}
                        </span>
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground truncate max-w-[180px]">
                        {legacy?.jobTitle ?? "—"}
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <div className="h-1.5 flex-1 max-w-[80px] rounded-full bg-muted overflow-hidden">
                            <div
                              className={cn(
                                "h-full rounded-full",
                                score >= 80 ? "bg-emerald-500" : score >= 60 ? "bg-amber-500" : "bg-rose-500",
                              )}
                              style={{ width: `${score}%` }}
                            />
                          </div>
                          <span className="text-xs font-semibold tabular-nums w-8 text-right">{score}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant={statusTone(legacy?.status)} className="text-[10px]">
                          {legacy?.status ?? "Sourced"}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-xs tabular-nums">{c.experience_years} yrs</TableCell>
                      <TableCell className="text-xs font-medium tabular-nums">
                        {c.expected_lpa !== undefined ? formatINR(c.expected_lpa) : "—"}
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground tabular-nums">
                        {legacy?.appliedOn ?? "—"}
                      </TableCell>
                      <TableCell>
                        <div className="opacity-0 group-hover:opacity-100 transition-opacity">
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="icon" className="h-7 w-7" aria-label={`Actions for ${c.name}`}>
                                <MoreHorizontal className="h-3.5 w-3.5" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem asChild>
                                <Link href={`/dashboard/candidates/${c.id}`} className="cursor-pointer">
                                  <Eye className="h-3.5 w-3.5 mr-2" /> View profile
                                </Link>
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => toast.success(`Advanced ${c.name}`)}>
                                <Check className="h-3.5 w-3.5 mr-2" /> Advance
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => toast.success(`Message sent to ${c.name}`)}>
                                <MessageSquare className="h-3.5 w-3.5 mr-2" /> Send message
                              </DropdownMenuItem>
                              <DropdownMenuSeparator />
                              <DropdownMenuItem
                                onClick={() => toast.error(`Rejected ${c.name}`)}
                                className="text-rose-600 focus:text-rose-700"
                              >
                                <XIcon className="h-3.5 w-3.5 mr-2" /> Reject
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      </TableCell>
                    </motion.tr>
                  );
                })}
                {pageRows.length === 0 && !isLoading && (
                  <TableRow>
                    <TableCell colSpan={9} className="text-center py-12 text-sm text-muted-foreground">
                      No candidates match your filters.
                      {activeFilterCount > 0 && (
                        <Button variant="ghost" size="sm" onClick={clearFilters} className="ml-2">
                          Clear filters
                        </Button>
                      )}
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between border-t px-4 py-2">
              <div className="text-xs text-muted-foreground tabular-nums">
                Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, filtered.length)} of {filtered.length}
              </div>
              <div className="flex items-center gap-1">
                <Button
                  variant="outline" size="sm" className="h-7 w-7 p-0"
                  onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}
                  aria-label="Previous page"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                </Button>
                <span className="text-xs px-2 tabular-nums">
                  {page} / {totalPages}
                </span>
                <Button
                  variant="outline" size="sm" className="h-7 w-7 p-0"
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page === totalPages}
                  aria-label="Next page"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function SortableHead({
  label, k, sortKey, sortDir, toggle, className,
}: {
  label: string; k: SortKey; sortKey: SortKey; sortDir: SortDir;
  toggle: (k: SortKey) => void; className?: string;
}) {
  const active = sortKey === k;
  return (
    <TableHead className={cn("text-xs", className)}>
      <button
        type="button" onClick={() => toggle(k)}
        className={cn(
          "inline-flex items-center gap-1 transition-colors",
          active ? "text-foreground" : "text-muted-foreground hover:text-foreground",
        )}
      >
        {label}
        {active ? (
          sortDir === "asc" ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />
        ) : (
          <ChevronDown className="h-3 w-3 opacity-30" />
        )}
      </button>
    </TableHead>
  );
}
