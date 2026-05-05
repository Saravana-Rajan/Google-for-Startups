"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Search, Filter, Download, Loader2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Card, CardContent } from "@/components/ui/card";
import { ScoreBadge } from "@/components/score-badge";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useCandidates } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import {
  candidates as legacyMockCandidates,
  mockCandidatesAsApi,
} from "@/lib/mock-data";
import type { Candidate } from "@/lib/types";
import { formatINR } from "@/lib/utils";

function legacyForId(id: string) {
  return legacyMockCandidates.find((c) => c.id === id);
}

function statusTone(stage?: string) {
  if (!stage) return "secondary" as const;
  if (stage === "Hired" || stage === "Offered") return "success" as const;
  if (stage === "Rejected" || stage === "Withdrawn") return "destructive" as const;
  if (stage === "HR" || stage === "Tech2") return "info" as const;
  return "secondary" as const;
}

export default function CandidatesPage() {
  const { data, error, isLoading } = useCandidates();
  const [search, setSearch] = useState("");

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);
  const candidates: Candidate[] =
    data ?? (apiUnreachable ? mockCandidatesAsApi() : []);

  const filtered = useMemo(() => {
    if (!search.trim()) return candidates;
    const q = search.toLowerCase();
    return candidates.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.email.toLowerCase().includes(q) ||
        c.current_company?.toLowerCase().includes(q)
    );
  }, [candidates, search]);

  return (
    <div className="space-y-6 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
            Candidates
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            {candidates.length} candidates across all jobs
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              className="pl-8 w-full sm:w-64"
              placeholder="Search by name, role…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              aria-label="Search candidates"
            />
          </div>
          <Button variant="outline" className="gap-1.5">
            <Filter className="h-4 w-4" /> Filter
          </Button>
          <Button variant="outline" className="gap-1.5">
            <Download className="h-4 w-4" /> Export
          </Button>
        </div>
      </div>

      {isLoading && !data && (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading candidates…
        </div>
      )}

      <Card>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Source</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Exp</TableHead>
                <TableHead>Expected</TableHead>
                <TableHead className="text-center">Score</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.map((c) => {
                const legacy = legacyForId(c.id);
                return (
                  <TableRow key={c.id} className="cursor-pointer">
                    <TableCell>
                      <Link
                        href={`/dashboard/candidates/${c.id}`}
                        className="block"
                      >
                        <div className="font-medium">{c.name}</div>
                        <div className="text-xs text-muted-foreground">
                          {c.current_company ?? "—"}
                          {c.current_location ? ` · ${c.current_location}` : ""}
                        </div>
                      </Link>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline">{c.source}</Badge>
                    </TableCell>
                    <TableCell className="text-sm">
                      {legacy?.jobTitle ?? "—"}
                    </TableCell>
                    <TableCell className="text-sm tabular-nums">
                      {c.experience_years} yrs
                    </TableCell>
                    <TableCell className="text-sm font-medium">
                      {c.expected_lpa !== undefined
                        ? formatINR(c.expected_lpa)
                        : "—"}
                    </TableCell>
                    <TableCell className="text-center">
                      <ScoreBadge score={legacy?.score ?? 70} />
                    </TableCell>
                    <TableCell>
                      <Badge variant={statusTone(legacy?.status)}>
                        {legacy?.status ?? "Sourced"}
                      </Badge>
                    </TableCell>
                  </TableRow>
                );
              })}
              {filtered.length === 0 && !isLoading && (
                <TableRow>
                  <TableCell
                    colSpan={7}
                    className="text-center py-12 text-sm text-muted-foreground"
                  >
                    No candidates match your filters.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
