/**
 * @fileoverview Candidate detail — premium 3-column profile page.
 *
 * Header: large avatar, name, current role/company, contact (with masked
 *         phone), source badge, match-score badge, current stage badge,
 *         action buttons (Advance, Reject, Schedule, Send message).
 * Left (25%):   Quick info — LinkedIn/GitHub/Naukri links, resume PDF placeholder
 *                + download, salary expectation, notice period.
 * Center (50%): Tabs — Pipeline (vertical timeline of rounds with score &
 *                decision reasons), Notes (recruiter notes), Documents
 *                (uploaded docs with verification status), Messages (email
 *                thread).
 * Right (25%):  Agent decision feed — every decision an agent made about this
 *                candidate, with avatar, timestamp, decision, why.
 * Sticky bottom: Primary action bar (Send to Tech-2 Interview).
 */
"use client";

import { use, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowLeft, Mail, Phone, MapPin, Briefcase, AlertTriangle,
  CheckCircle2, Clock, XCircle, Loader2, Linkedin, Github, FileText,
  Download, MessageSquare, Send, Globe, Eye, EyeOff, Wallet, Hourglass,
  ChevronRight, X as XIcon, ShieldCheck, ShieldAlert,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ScoreBadge } from "@/components/score-badge";
import { AgentAvatar } from "@/components/agent-avatar";
import { Textarea } from "@/components/ui/textarea";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useCandidate } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import {
  allCandidates as legacyAllCandidates,
  mockExtendedCandidatesAsApi,
  sampleRoundResults,
  PIPELINE_STAGES,
  type PipelineStage,
  type RoundResult,
  type AgentName,
  documents as sampleDocs,
} from "@/lib/mock-data";
import type { Candidate, CandidateSource } from "@/lib/types";
import { cn, formatINR, initials } from "@/lib/utils";

const SOURCE_ICON: Record<CandidateSource, React.ComponentType<{ className?: string }>> = {
  LinkedIn: Linkedin, Naukri: Globe, GitHub: Github, Email: Mail,
  Referral: Mail, Internal: Mail, "Career Site": Globe,
};

const roundIcon = (status: RoundResult["status"]) => {
  switch (status) {
    case "Passed": return <CheckCircle2 className="h-4 w-4 text-emerald-600" />;
    case "Failed": return <XCircle className="h-4 w-4 text-rose-600" />;
    case "Pending": return <Clock className="h-4 w-4 text-amber-600" />;
    case "In Progress": return <Clock className="h-4 w-4 text-sky-600" />;
  }
};

const fallbackResults: RoundResult[] = [
  { round: "MCQ", date: "—", status: "Pending", feedback: "Not yet attempted.", evaluator: "MCQ Generator" },
  { round: "Coding", date: "—", status: "Pending", feedback: "Not yet attempted.", evaluator: "Coding Evaluator" },
  { round: "Tech1", date: "—", status: "Pending", feedback: "Not yet scheduled.", evaluator: "Tech Interviewer" },
  { round: "Tech2", date: "—", status: "Pending", feedback: "Not yet scheduled.", evaluator: "Tech Interviewer" },
  { round: "HR", date: "—", status: "Pending", feedback: "Not yet scheduled.", evaluator: "HR Interviewer" },
];

const docStatusBadge = (s: string) => {
  if (s === "verified") return <Badge variant="success" className="text-[10px]">Verified</Badge>;
  if (s === "uploaded") return <Badge variant="info" className="text-[10px]">Pending review</Badge>;
  if (s === "failed") return <Badge variant="destructive" className="text-[10px]">Failed</Badge>;
  return <Badge variant="outline" className="text-[10px]">Not uploaded</Badge>;
};

export default function CandidateDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { data, error, isLoading } = useCandidate(id);
  const [phoneRevealed, setPhoneRevealed] = useState(false);
  const [note, setNote] = useState("");
  const [reply, setReply] = useState("");

  // "Advance to next round" dialog state. We default the schedule field to
  // a date 2 days out so HR isn't typing from scratch.
  const [advanceOpen, setAdvanceOpen] = useState(false);
  const [scheduleDate, setScheduleDate] = useState<string>(() => {
    const d = new Date();
    d.setDate(d.getDate() + 2);
    return d.toISOString().slice(0, 10); // YYYY-MM-DD for native date input
  });

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);

  const fallback: Candidate | undefined = mockExtendedCandidatesAsApi().find((c) => c.id === id);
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

  const legacy = legacyAllCandidates.find((c) => c.id === id);
  const rounds = sampleRoundResults[candidate.id] ?? fallbackResults;
  const score = legacy?.score ?? 72;
  const flags = legacy?.flags ?? [];
  const SourceIcon = SOURCE_ICON[candidate.source] ?? Globe;
  const phoneMasked = candidate.phone ? `+91 *****${candidate.phone.slice(-4)}` : "—";

  // Compute the next pipeline stage for the Advance dialog. legacy.status
  // can be "Rejected" or "Withdrawn" too; in those cases we fall back to
  // "Sourced" so the demo still has a sensible "next stage" to show.
  const rawStatus = legacy?.status;
  const currentStage: PipelineStage =
    rawStatus && PIPELINE_STAGES.includes(rawStatus as PipelineStage)
      ? (rawStatus as PipelineStage)
      : "Sourced";
  const currentStageIdx = PIPELINE_STAGES.indexOf(currentStage);
  const nextStage: PipelineStage =
    currentStageIdx >= 0 && currentStageIdx < PIPELINE_STAGES.length - 1
      ? PIPELINE_STAGES[currentStageIdx + 1]
      : currentStage;
  const nextStageLabel = stageDisplayLabel(nextStage);

  const decisions = [
    { agent: "Resume Scorer" as AgentName, decision: "ADVANCE" as const, reason: `Strong fit on role. Score ${score}/100.`, ts: "Apr 16, 09:14" },
    { agent: "Sourcer" as AgentName, decision: "ADVANCE" as const, reason: `Sourced from ${candidate.source}, salary band aligned.`, ts: "Apr 16, 09:02" },
    { agent: "MCQ Generator" as AgentName, decision: rounds[0]?.status === "Passed" ? "ADVANCE" as const : "HOLD" as const, reason: rounds[0]?.feedback ?? "Awaiting submission.", ts: "Apr 17, 10:40" },
    { agent: "Coding Evaluator" as AgentName, decision: rounds[1]?.status === "Passed" ? "ADVANCE" as const : "HOLD" as const, reason: rounds[1]?.feedback ?? "Awaiting submission.", ts: "Apr 19, 14:22" },
    { agent: "Tech Interviewer" as AgentName, decision: rounds[2]?.status === "Passed" ? "ADVANCE" as const : "HOLD" as const, reason: rounds[2]?.feedback ?? "Not yet scheduled.", ts: "Apr 22, 11:08" },
    ...(flags.length > 0
      ? [{ agent: "Cheat Detector" as AgentName, decision: "REJECT" as const, reason: flags.join("; "), ts: "Apr 17, 10:55" }]
      : []),
  ];

  const messages = [
    { from: "HireJays", body: `Hi ${candidate.name.split(" ")[0]}, thanks for applying! Your MCQ test link is ready.`, ts: "Apr 17, 09:00" },
    { from: candidate.name.split(" ")[0], body: "Got it — submitting before EOD today.", ts: "Apr 17, 11:42" },
    { from: "Scheduler", body: "Tech-1 with Arjun confirmed for tomorrow at 11:00 IST. Calendar invite sent.", ts: "Apr 21, 18:00" },
  ];

  return (
    <div className="space-y-6 animate-fade-in pb-20">
      <ApiStatusBanner show={apiUnreachable} />

      <Button asChild variant="ghost" size="sm" className="gap-1.5 -ml-2">
        <Link href="/dashboard/candidates">
          <ArrowLeft className="h-4 w-4" /> Back to candidates
        </Link>
      </Button>

      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div className="flex items-start gap-4 min-w-0">
          <div className="grid h-20 w-20 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-primary/30 to-accent/30 text-2xl font-bold text-primary ring-4 ring-background shadow-elevated">
            {initials(candidate.name)}
          </div>
          <div className="min-w-0">
            <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">{candidate.name}</h1>
            <div className="text-sm text-muted-foreground mt-1">
              {candidate.experience_years} yrs at <span className="text-foreground font-medium">{candidate.current_company ?? "—"}</span>
              {legacy?.jobTitle && <> · Applying for <span className="text-foreground font-medium">{legacy.jobTitle}</span></>}
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <Badge variant="outline" className="gap-1">
                <SourceIcon className="h-3 w-3" /> {candidate.source}
              </Badge>
              <Badge variant={score >= 80 ? "success" : score >= 60 ? "warning" : "destructive"} className="gap-1">
                Match {score}/100
              </Badge>
              <Badge variant="info">Stage: {legacy?.status ?? "Sourced"}</Badge>
              {legacy?.appliedOn && <Badge variant="secondary" className="gap-1">Applied {legacy.appliedOn}</Badge>}
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-muted-foreground">
              <span className="flex items-center gap-1.5"><Mail className="h-3.5 w-3.5" /> {candidate.email}</span>
              {candidate.phone && (
                <button
                  type="button"
                  onClick={() => setPhoneRevealed((v) => !v)}
                  className="flex items-center gap-1.5 hover:text-foreground transition-colors"
                  aria-label={phoneRevealed ? "Hide phone" : "Reveal phone"}
                >
                  <Phone className="h-3.5 w-3.5" />
                  <span className="tabular-nums">{phoneRevealed ? candidate.phone : phoneMasked}</span>
                  {phoneRevealed ? <EyeOff className="h-3 w-3" /> : <Eye className="h-3 w-3" />}
                </button>
              )}
              {candidate.current_location && (
                <span className="flex items-center gap-1.5"><MapPin className="h-3.5 w-3.5" /> {candidate.current_location}</span>
              )}
            </div>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" className="gap-1.5" onClick={() => toast.success(`Message drafted to ${candidate.name}`)}>
            <MessageSquare className="h-3.5 w-3.5" /> Message
          </Button>
          <Button variant="outline" size="sm" className="gap-1.5 text-rose-600 hover:text-rose-700" onClick={() => toast.error(`Rejected ${candidate.name}`)}>
            <XIcon className="h-3.5 w-3.5" /> Reject
          </Button>
          {/* Prominent primary action — the entire flow gating revolves
              around this button. HR clicks it to unlock the next round in
              the candidate's portal. */}
          <Button
            size="lg"
            className="gap-1.5 shadow-xs"
            onClick={() => setAdvanceOpen(true)}
          >
            <ChevronRight className="h-4 w-4" /> Advance to next round
          </Button>
        </div>
      </div>

      {/* Cheat flags banner */}
      {flags.length > 0 && (
        <Card className="border-amber-300 bg-amber-50 dark:bg-amber-950/20 dark:border-amber-800">
          <CardContent className="flex items-start gap-3 p-4">
            <AlertTriangle className="h-5 w-5 text-amber-600 mt-0.5 shrink-0" />
            <div>
              <h3 className="font-semibold text-amber-900 dark:text-amber-200">Flags raised</h3>
              <ul className="mt-1 text-sm text-amber-800 dark:text-amber-300 space-y-0.5 list-disc list-inside">
                {flags.map((f) => (<li key={f}>{f}</li>))}
              </ul>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Three-column layout */}
      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,25fr)_minmax(0,50fr)_minmax(0,25fr)] gap-4">
        {/* LEFT — Quick info */}
        <div className="space-y-4">
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Profile links</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <ProfileLink icon={Linkedin} label="LinkedIn" href="#" color="text-sky-600" />
              <ProfileLink icon={Github} label="GitHub" href="#" color="text-foreground" />
              <ProfileLink icon={Globe} label="Naukri" href="#" color="text-rose-600" />
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Resume</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="rounded-lg border border-dashed border-border bg-muted/40 p-4 text-center">
                <FileText className="h-7 w-7 mx-auto text-muted-foreground" />
                <div className="text-xs font-medium mt-2 truncate">{candidate.name}_Resume.pdf</div>
                <div className="text-[11px] text-muted-foreground">2.1 MB · 3 pages</div>
                <Button variant="outline" size="sm" className="mt-3 w-full gap-1.5" onClick={() => toast.success("Downloaded")}>
                  <Download className="h-3.5 w-3.5" /> Download
                </Button>
              </div>
              {candidate.resume_summary && (
                <p className="text-[11px] text-muted-foreground mt-3 leading-relaxed">
                  {candidate.resume_summary}
                </p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Compensation</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center gap-2">
                <Wallet className="h-4 w-4 text-emerald-600" />
                <div>
                  <div className="text-[11px] text-muted-foreground">Expected</div>
                  <div className="text-sm font-semibold tabular-nums">
                    {candidate.expected_lpa !== undefined ? formatINR(candidate.expected_lpa) : "—"}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Hourglass className="h-4 w-4 text-amber-600" />
                <div>
                  <div className="text-[11px] text-muted-foreground">Notice period</div>
                  <div className="text-sm font-semibold">{(candidate.experience_years || 0) > 5 ? "60 days" : "30 days"}</div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Briefcase className="h-4 w-4 text-violet-600" />
                <div>
                  <div className="text-[11px] text-muted-foreground">Current role</div>
                  <div className="text-sm font-semibold truncate">{candidate.current_company ?? "—"}</div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Proctoring history — mock summary so HR can see the cheat-detector
           *  output per round at a glance. Numbers are demo-only; once the
           *  backend events endpoint is wired the totals + severity flow in
           *  from there. */}
          <ProctoringHistoryCard candidateId={candidate.id ?? ""} />
        </div>

        {/* CENTER — Tabs */}
        <div>
          <Tabs defaultValue="pipeline">
            <TabsList className="grid w-full grid-cols-4">
              <TabsTrigger value="pipeline">Pipeline</TabsTrigger>
              <TabsTrigger value="notes">Notes</TabsTrigger>
              <TabsTrigger value="docs">Documents</TabsTrigger>
              <TabsTrigger value="messages">Messages</TabsTrigger>
            </TabsList>

            {/* Pipeline timeline */}
            <TabsContent value="pipeline" className="mt-4">
              <Card>
                <CardContent className="p-5">
                  <ol className="relative ms-1">
                    {rounds.map((r, i) => (
                      <motion.li
                        key={i}
                        initial={{ opacity: 0, x: 6 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.25, delay: i * 0.05 }}
                        className="relative pl-8 pb-5 last:pb-0"
                      >
                        {i < rounds.length - 1 && (
                          <span className="absolute left-3 top-7 bottom-0 w-px bg-border" />
                        )}
                        <span className="absolute left-0 top-1 grid h-6 w-6 place-items-center rounded-full bg-card ring-2 ring-border">
                          {roundIcon(r.status)}
                        </span>
                        <div className="flex items-baseline justify-between gap-2 mb-0.5">
                          <h4 className="text-sm font-semibold">{r.round}</h4>
                          <span className="text-[11px] text-muted-foreground tabular-nums">{r.date}</span>
                        </div>
                        <div className="flex items-center gap-2 mb-1">
                          <Badge
                            variant={
                              r.status === "Passed" ? "success" :
                              r.status === "Failed" ? "destructive" : "secondary"
                            }
                            className="text-[10px]"
                          >
                            {r.status}
                          </Badge>
                          {r.score !== undefined && <ScoreBadge score={r.score} />}
                        </div>
                        <p className="text-xs text-muted-foreground leading-relaxed">{r.feedback}</p>
                        <div className="mt-1.5 inline-flex items-center gap-1 text-[10px] text-muted-foreground">
                          <span>by</span>
                          <AgentAvatar name={r.evaluator as AgentName} size="xs" showLabel />
                        </div>
                      </motion.li>
                    ))}
                  </ol>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Notes */}
            <TabsContent value="notes" className="mt-4">
              <Card>
                <CardContent className="p-5 space-y-4">
                  <div className="space-y-2">
                    <Note author="Ravi Menon" body="Strong technical depth. Confirm comp expectations early — they may have a competing offer." ts="Apr 22, 16:12" />
                    <Note author="Anjana Pillai" body="Cultural fit looks good based on Tech-1 transcript. Pushing to Tech-2 with Vikram." ts="Apr 22, 17:30" />
                  </div>
                  <div className="border-t border-border/70 pt-4">
                    <Textarea
                      rows={3} placeholder="Add a note for the team…"
                      value={note} onChange={(e) => setNote(e.target.value)}
                    />
                    <div className="flex justify-end mt-2">
                      <Button
                        size="sm" disabled={!note.trim()}
                        onClick={() => { toast.success("Note added"); setNote(""); }}
                      >
                        <Send className="h-3.5 w-3.5" /> Post note
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Documents */}
            <TabsContent value="docs" className="mt-4">
              <Card>
                <CardContent className="p-5">
                  <ul className="divide-y divide-border/70">
                    {sampleDocs.map((d) => (
                      <li key={d.id} className="flex items-center justify-between gap-3 py-3">
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="grid h-8 w-8 place-items-center rounded-md bg-muted">
                            <FileText className="h-4 w-4 text-muted-foreground" />
                          </div>
                          <div className="min-w-0">
                            <div className="text-sm font-medium truncate">{d.label}</div>
                            <div className="text-[11px] text-muted-foreground truncate">{d.description}</div>
                          </div>
                        </div>
                        {docStatusBadge(d.status)}
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Messages */}
            <TabsContent value="messages" className="mt-4">
              <Card>
                <CardContent className="p-5 space-y-3">
                  {messages.map((m, i) => {
                    const isOutbound = m.from !== candidate.name.split(" ")[0];
                    return (
                      <div key={i} className={cn("flex", isOutbound ? "justify-start" : "justify-end")}>
                        <div className={cn("max-w-[80%] rounded-2xl px-3 py-2 text-sm", isOutbound ? "bg-muted/60" : "bg-primary/10 text-primary")}>
                          <div className="text-[10px] uppercase tracking-wider opacity-70 mb-0.5">{m.from} · {m.ts}</div>
                          <div className="leading-snug">{m.body}</div>
                        </div>
                      </div>
                    );
                  })}
                  <div className="border-t border-border/70 pt-3">
                    <Textarea
                      rows={2} placeholder={`Reply to ${candidate.name.split(" ")[0]}…`}
                      value={reply} onChange={(e) => setReply(e.target.value)}
                    />
                    <div className="flex justify-end mt-2">
                      <Button
                        size="sm" disabled={!reply.trim()}
                        onClick={() => { toast.success("Message sent"); setReply(""); }}
                      >
                        <Send className="h-3.5 w-3.5" /> Send
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>

        {/* RIGHT — Agent decisions feed */}
        <div>
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Agent decisions</CardTitle>
              <p className="text-[11px] text-muted-foreground mt-0.5">
                Every decision an agent made about {candidate.name.split(" ")[0]}
              </p>
            </CardHeader>
            <CardContent className="space-y-3">
              {decisions.map((d, i) => {
                const tone = d.decision === "ADVANCE" ? "success" : d.decision === "REJECT" ? "destructive" : "warning";
                return (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, y: 4 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.22, delay: i * 0.04 }}
                    className="rounded-lg border border-border/70 p-2.5"
                  >
                    <div className="flex items-start gap-2 mb-1.5">
                      <AgentAvatar name={d.agent} size="xs" />
                      <div className="min-w-0 flex-1">
                        <div className="flex items-baseline justify-between gap-2">
                          <span className="text-[11px] font-semibold uppercase tracking-wide">{d.agent}</span>
                          <span className="text-[9px] text-muted-foreground tabular-nums shrink-0">{d.ts}</span>
                        </div>
                        <Badge variant={tone as "success" | "destructive" | "warning"} className="mt-0.5 text-[9px] px-1.5 py-0">
                          {d.decision}
                        </Badge>
                      </div>
                    </div>
                    <p className="text-[11px] text-muted-foreground leading-snug pl-7">{d.reason}</p>
                  </motion.div>
                );
              })}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Sticky bottom bar */}
      <div className="fixed bottom-0 left-0 right-0 z-30 border-t bg-background/95 backdrop-blur-sm shadow-elevated">
        <div className="max-w-[1400px] mx-auto px-4 md:px-8 py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div className="text-xs text-muted-foreground">
            Next recommended action:{" "}
            <span className="text-foreground font-medium">
              Send to {nextStageLabel}
            </span>
          </div>
          <Button className="gap-1.5" onClick={() => setAdvanceOpen(true)}>
            <ChevronRight className="h-4 w-4" /> Send to {nextStageLabel}
          </Button>
        </div>
      </div>

      {/* Advance-to-next-round dialog. Mock: clicking Send shows a toast
          telling the recruiter the candidate's portal will now show the
          next round unlocked. No real email is sent — this is a UI stub. */}
      <Dialog open={advanceOpen} onOpenChange={setAdvanceOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              Send {nextStageLabel} invite to {candidate.name}?
            </DialogTitle>
            <DialogDescription>
              The candidate will see the {nextStageLabel} round unlocked in
              their portal and receive a calendar invite for the time you
              schedule below.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="advance-date">Schedule for</Label>
            <Input
              id="advance-date"
              type="date"
              value={scheduleDate}
              onChange={(e) => setScheduleDate(e.target.value)}
              min={new Date().toISOString().slice(0, 10)}
            />
            <p className="text-xs text-body-subtle">
              {nextStageLabel} typically lasts 45–60 minutes. The candidate
              can confirm the slot from their portal.
            </p>
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setAdvanceOpen(false)}
            >
              Cancel
            </Button>
            <Button
              onClick={() => {
                setAdvanceOpen(false);
                toast.success(
                  `Invite sent — ${candidate.name.split(" ")[0]} will see ${nextStageLabel} unlocked in their portal.`,
                );
              }}
            >
              <Send className="h-3.5 w-3.5" /> Send
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

/**
 * Pretty-print pipeline stage names for the recruiter UI. "Tech1" reads as
 * "Tech-1 Interview", etc. — keeps the dialog copy human.
 */
function stageDisplayLabel(stage: PipelineStage): string {
  switch (stage) {
    case "Sourced": return "Sourced";
    case "MCQ": return "MCQ Test";
    case "Coding": return "Coding Test";
    case "Tech1": return "Tech-1 Interview";
    case "Tech2": return "Tech-2 Interview";
    case "HR": return "HR Round";
    case "Offered": return "Offer";
    case "Hired": return "Onboarding";
  }
}

function ProfileLink({
  icon: Icon, label, href, color,
}: { icon: React.ComponentType<{ className?: string }>; label: string; href: string; color: string }) {
  return (
    <a
      href={href} target="_blank" rel="noreferrer"
      className="flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-muted/60 transition-colors group"
    >
      <Icon className={cn("h-4 w-4", color)} />
      <span className="text-sm">{label}</span>
      <ChevronRight className="h-3 w-3 ml-auto text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
    </a>
  );
}

function Note({ author, body, ts }: { author: string; body: string; ts: string }) {
  return (
    <div className="rounded-lg border border-border/70 p-3">
      <div className="flex items-baseline justify-between mb-1">
        <span className="text-xs font-semibold">{author}</span>
        <span className="text-[10px] text-muted-foreground tabular-nums">{ts}</span>
      </div>
      <p className="text-sm text-muted-foreground leading-relaxed">{body}</p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Proctoring history — mock summary surfacing the cheat-detector results
// per round on the recruiter's candidate detail page. Numbers are demo-only;
// once the backend events endpoint is wired the totals + severity flow in
// from there. Keyed by `candidateId` so different rows in the table show
// stable but distinct mock data.
// ---------------------------------------------------------------------------
interface ProctoringRoundSummary {
  round: "MCQ" | "Coding" | "Tech-1" | "Tech-2";
  total: number;
  high: number;
  medium: number;
  low: number;
}

function mockProctoringHistory(candidateId: string): ProctoringRoundSummary[] {
  // Simple deterministic hash so the same candidateId always shows the
  // same mock numbers across page reloads. Avoids "did the data change?"
  // confusion during a demo.
  let h = 0;
  for (let i = 0; i < candidateId.length; i += 1) {
    h = (h * 31 + candidateId.charCodeAt(i)) >>> 0;
  }
  const pick = (offset: number, max: number) =>
    ((h >> (offset * 3)) & 0xff) % (max + 1);
  return [
    { round: "MCQ", total: pick(0, 6), high: pick(1, 1), medium: pick(2, 2), low: pick(3, 3) },
    { round: "Coding", total: pick(4, 8), high: pick(5, 2), medium: pick(6, 3), low: pick(7, 3) },
    { round: "Tech-1", total: pick(0, 4), high: 0, medium: pick(1, 2), low: pick(2, 2) },
    { round: "Tech-2", total: 0, high: 0, medium: 0, low: 0 },
  ];
}

function ProctoringHistoryCard({ candidateId }: { candidateId: string }) {
  const history = mockProctoringHistory(candidateId);
  const totalEvents = history.reduce((s, r) => s + r.total, 0);
  const totalHigh = history.reduce((s, r) => s + r.high, 0);
  const overallTone = totalHigh > 0
    ? "border-rose-300 bg-rose-50 text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300"
    : totalEvents > 4
      ? "border-amber-300 bg-amber-50 text-amber-700 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-300"
      : "border-emerald-300 bg-emerald-50 text-emerald-700 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300";

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm flex items-center gap-2">
          <ShieldCheck className="h-3.5 w-3.5 text-primary" />
          Proctoring history
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div
          className={cn(
            "rounded-md border px-3 py-2 text-[11px] font-medium flex items-center gap-2",
            overallTone,
          )}
        >
          {totalHigh > 0 ? (
            <ShieldAlert className="h-3.5 w-3.5" />
          ) : (
            <ShieldCheck className="h-3.5 w-3.5" />
          )}
          {totalHigh > 0
            ? `${totalHigh} high-severity event${totalHigh === 1 ? "" : "s"} flagged`
            : totalEvents === 0
              ? "Clean across all rounds"
              : `${totalEvents} minor event${totalEvents === 1 ? "" : "s"} — no escalations`}
        </div>
        <ul className="space-y-1.5">
          {history.map((row) => (
            <li
              key={row.round}
              className="flex items-center justify-between rounded-md border border-border/60 px-2.5 py-1.5"
            >
              <div className="flex items-center gap-2 min-w-0">
                <span className="text-[11px] font-mono font-semibold w-12 shrink-0">
                  {row.round}
                </span>
                <span className="text-[11px] text-muted-foreground truncate">
                  {row.total === 0 ? "no events recorded" : `${row.total} event${row.total === 1 ? "" : "s"}`}
                </span>
              </div>
              <div className="flex items-center gap-1 shrink-0">
                {row.high > 0 && (
                  <SeverityChip dotClass="bg-rose-500" label={String(row.high)} title="High" />
                )}
                {row.medium > 0 && (
                  <SeverityChip dotClass="bg-amber-500" label={String(row.medium)} title="Medium" />
                )}
                {row.low > 0 && (
                  <SeverityChip dotClass="bg-emerald-500" label={String(row.low)} title="Low" />
                )}
                {row.total === 0 && (
                  <span className="text-[10px] text-muted-foreground italic">—</span>
                )}
              </div>
            </li>
          ))}
        </ul>
        <p className="text-[10px] text-muted-foreground leading-relaxed">
          Mock summary for the demo. Real totals stream in from the
          cheat-detector backend once the events endpoint is wired.
        </p>
      </CardContent>
    </Card>
  );
}

function SeverityChip({
  dotClass,
  label,
  title,
}: {
  dotClass: string;
  label: string;
  title: string;
}) {
  return (
    <span
      className="inline-flex items-center gap-1 rounded-full border border-border/60 bg-muted/30 px-1.5 py-0.5 text-[10px] font-mono tabular-nums"
      title={title}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", dotClass)} aria-hidden />
      {label}
    </span>
  );
}
