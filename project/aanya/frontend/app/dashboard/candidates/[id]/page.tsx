"use client";

import { use } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  Mail,
  Phone,
  MapPin,
  Briefcase,
  Calendar,
  AlertTriangle,
  CheckCircle2,
  Clock,
  XCircle,
  Loader2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { ScoreBadge } from "@/components/score-badge";
import { AgentAvatar } from "@/components/agent-avatar";
import { Separator } from "@/components/ui/separator";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useCandidate } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import {
  candidates as legacyMockCandidates,
  mockCandidatesAsApi,
  sampleRoundResults,
  type RoundResult,
  type AgentName,
} from "@/lib/mock-data";
import type { Candidate } from "@/lib/types";
import { formatINR, initials } from "@/lib/utils";

const roundIcon = (status: RoundResult["status"]) => {
  switch (status) {
    case "Passed":
      return <CheckCircle2 className="h-4 w-4 text-emerald-600" />;
    case "Failed":
      return <XCircle className="h-4 w-4 text-rose-600" />;
    case "Pending":
      return <Clock className="h-4 w-4 text-amber-600" />;
    case "In Progress":
      return <Clock className="h-4 w-4 text-sky-600" />;
  }
};

const fallbackResults: RoundResult[] = [
  { round: "MCQ", date: "—", status: "Pending", feedback: "Not yet attempted.", evaluator: "MCQ Generator" },
  { round: "Coding", date: "—", status: "Pending", feedback: "Not yet attempted.", evaluator: "Coding Evaluator" },
  { round: "Tech1", date: "—", status: "Pending", feedback: "Not yet scheduled.", evaluator: "Tech Interviewer" },
  { round: "Tech2", date: "—", status: "Pending", feedback: "Not yet scheduled.", evaluator: "Tech Interviewer" },
  { round: "HR", date: "—", status: "Pending", feedback: "Not yet scheduled.", evaluator: "HR Interviewer" },
];

export default function CandidateDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const { data, error, isLoading } = useCandidate(id);

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);

  const fallback: Candidate | undefined = apiUnreachable
    ? mockCandidatesAsApi().find((c) => c.id === id)
    : undefined;
  const candidate = data ?? fallback;

  if (isLoading && !candidate) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin" /> Loading candidate…
      </div>
    );
  }

  if (!candidate) {
    return (
      <div className="space-y-4">
        <ApiStatusBanner show={apiUnreachable} />
        <Card>
          <CardContent className="p-12 text-center">
            <p className="text-sm text-muted-foreground">
              Candidate <span className="font-mono">{id}</span> was not found.
            </p>
            <Button asChild variant="outline" className="mt-4">
              <Link href="/dashboard/candidates">Back to candidates</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Lookup richer mock context (rounds/flags) for the demo.
  const legacy = legacyMockCandidates.find((c) => c.id === id);
  const rounds = sampleRoundResults[candidate.id] ?? fallbackResults;
  const score = legacy?.score ?? 72;
  const flags = legacy?.flags ?? [];

  return (
    <div className="space-y-6 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      <Button asChild variant="ghost" size="sm" className="gap-1.5 -ml-2">
        <Link href="/dashboard/candidates">
          <ArrowLeft className="h-4 w-4" /> Back to candidates
        </Link>
      </Button>

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
        <div className="flex items-start gap-4 min-w-0">
          <Avatar className="h-16 w-16">
            <AvatarFallback className="bg-primary/15 text-primary text-lg font-semibold">
              {initials(candidate.name)}
            </AvatarFallback>
          </Avatar>
          <div className="min-w-0">
            <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
              {candidate.name}
            </h1>
            <div className="text-sm text-muted-foreground mt-1">
              Applying for{" "}
              <span className="text-foreground font-medium">
                {legacy?.jobTitle ?? "—"}
              </span>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-muted-foreground">
              <span className="flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5" /> {candidate.email}
              </span>
              {candidate.phone && (
                <span className="flex items-center gap-1.5">
                  <Phone className="h-3.5 w-3.5" /> {candidate.phone}
                </span>
              )}
              {candidate.current_location && (
                <span className="flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5" /> {candidate.current_location}
                </span>
              )}
              <span className="flex items-center gap-1.5">
                <Briefcase className="h-3.5 w-3.5" /> {candidate.experience_years}{" "}
                yrs · {candidate.current_company ?? "—"}
              </span>
              {legacy?.appliedOn && (
                <span className="flex items-center gap-1.5">
                  <Calendar className="h-3.5 w-3.5" /> Applied {legacy.appliedOn}
                </span>
              )}
            </div>
          </div>
        </div>
        <div className="flex flex-col items-end gap-2">
          <ScoreBadge score={score} className="text-sm px-3 py-1" />
          {legacy?.status && <Badge variant="outline">{legacy.status}</Badge>}
          {candidate.expected_lpa !== undefined && (
            <span className="text-sm font-medium">
              {formatINR(candidate.expected_lpa)} expected
            </span>
          )}
        </div>
      </div>

      {/* Cheat flags */}
      {flags.length > 0 && (
        <Card className="border-amber-300 bg-amber-50 dark:bg-amber-950/20 dark:border-amber-800">
          <CardContent className="flex items-start gap-3 p-4">
            <AlertTriangle className="h-5 w-5 text-amber-600 mt-0.5 shrink-0" />
            <div>
              <h3 className="font-semibold text-amber-900 dark:text-amber-200">
                Flags raised
              </h3>
              <ul className="mt-1 text-sm text-amber-800 dark:text-amber-300 space-y-0.5 list-disc list-inside">
                {flags.map((f) => (
                  <li key={f}>{f}</li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Tabs */}
      <Tabs defaultValue="rounds">
        <TabsList>
          <TabsTrigger value="rounds">All Rounds</TabsTrigger>
          <TabsTrigger value="resume">Resume</TabsTrigger>
          <TabsTrigger value="decisions">Decisions</TabsTrigger>
        </TabsList>

        <TabsContent value="rounds" className="mt-4 space-y-3">
          {rounds.map((r, idx) => (
            <Card key={idx}>
              <CardContent className="p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="grid h-9 w-9 shrink-0 place-items-center rounded-md bg-muted">
                      {roundIcon(r.status)}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <h3 className="font-semibold">{r.round}</h3>
                        <Badge
                          variant={
                            r.status === "Passed"
                              ? "success"
                              : r.status === "Failed"
                              ? "destructive"
                              : "secondary"
                          }
                          className="text-[10px]"
                        >
                          {r.status}
                        </Badge>
                        <span className="text-xs text-muted-foreground">
                          · {r.date}
                        </span>
                      </div>
                      <p className="text-sm text-muted-foreground mt-1 leading-relaxed">
                        {r.feedback}
                      </p>
                      <div className="mt-2 flex items-center gap-1.5 text-[11px] text-muted-foreground">
                        <span>Evaluated by</span>
                        <AgentAvatar
                          name={r.evaluator as AgentName}
                          size="sm"
                          showLabel
                        />
                      </div>
                    </div>
                  </div>
                  {r.score !== undefined && <ScoreBadge score={r.score} />}
                </div>
              </CardContent>
            </Card>
          ))}
        </TabsContent>

        <TabsContent value="resume" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle>Resume Summary</CardTitle>
              <p className="text-xs text-muted-foreground mt-1">
                Auto-extracted by Resume Scorer
              </p>
            </CardHeader>
            <CardContent>
              <p className="text-sm leading-relaxed">
                {candidate.resume_summary ?? legacy?.resumeSummary ?? "—"}
              </p>
              <Separator className="my-4" />
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
                <Stat
                  label="Experience"
                  value={`${candidate.experience_years} yrs`}
                />
                <Stat
                  label="Expected"
                  value={
                    candidate.expected_lpa !== undefined
                      ? formatINR(candidate.expected_lpa)
                      : "—"
                  }
                />
                <Stat label="Source" value={candidate.source} />
                <Stat label="Score" value={String(score)} />
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="decisions" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle>Decision Trail</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <DecisionRow
                agent="Resume Scorer"
                decision="ADVANCE"
                reason={`Strong fit on role. Score ${score}/100.`}
              />
              <DecisionRow
                agent="MCQ Generator"
                decision="ADVANCE"
                reason="26/30 passed. Clear MCQ threshold of 22."
              />
              <DecisionRow
                agent="Coding Evaluator"
                decision="ADVANCE"
                reason="Both problems solved cleanly. Edge cases handled."
              />
              <DecisionRow
                agent="Tech Interviewer"
                decision="ADVANCE"
                reason="VP eng to confirm in Tech-2."
              />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="font-semibold mt-0.5">{value}</div>
    </div>
  );
}

function DecisionRow({
  agent,
  decision,
  reason,
}: {
  agent: AgentName;
  decision: "ADVANCE" | "REJECT" | "HOLD";
  reason: string;
}) {
  const tone =
    decision === "ADVANCE"
      ? "success"
      : decision === "REJECT"
      ? "destructive"
      : "warning";
  return (
    <div className="flex items-start gap-3 rounded-md border p-3">
      <AgentAvatar name={agent} size="md" />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold">{agent}</span>
          <Badge
            variant={tone as "success" | "destructive" | "warning"}
            className="text-[10px]"
          >
            {decision}
          </Badge>
        </div>
        <p className="text-sm text-muted-foreground mt-1">{reason}</p>
      </div>
    </div>
  );
}
