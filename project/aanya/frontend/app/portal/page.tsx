/**
 * @fileoverview Candidate portal landing — distinctive layout featuring a big
 * display-font greeting, a vertical step indicator showing the candidate's
 * journey through the funnel, the next required action as a prominent card,
 * and a timeline of past round results with score badges.
 */
"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  CheckCircle2,
  Circle,
  Clock,
  Calendar,
  Video,
  ArrowRight,
  AlertCircle,
  Code2,
  FileText,
  Cpu,
  Server,
  Heart,
  FileSignature,
  PartyPopper,
  Search,
  Lock,
  type LucideIcon,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScoreBadge } from "@/components/score-badge";
import { currentCandidate, PIPELINE_STAGES, type PipelineStage } from "@/lib/mock-data";
import { cn } from "@/lib/utils";

const stageMeta: Record<
  PipelineStage,
  { label: string; Icon: LucideIcon }
> = {
  Sourced: { label: "Application received", Icon: Search },
  MCQ: { label: "MCQ test", Icon: FileText },
  Coding: { label: "Coding test", Icon: Code2 },
  Tech1: { label: "Tech-1 with Arjun", Icon: Cpu },
  Tech2: { label: "Tech-2 with Vikram", Icon: Server },
  HR: { label: "HR with Ananya", Icon: Heart },
  Offered: { label: "Offer", Icon: FileSignature },
  Hired: { label: "Day 1", Icon: PartyPopper },
};

export default function PortalHomePage() {
  const stageIdx = PIPELINE_STAGES.indexOf(currentCandidate.currentStage);
  const firstName = currentCandidate.name.split(" ")[0];
  const urgentAction = currentCandidate.actionItems.find((a) => a.urgent);

  return (
    <div className="space-y-10 animate-fade-in">
      {/* Hero greeting */}
      <div>
        <div className="text-[11px] uppercase tracking-wider font-semibold text-primary mb-2">
          Welcome back
        </div>
        <h1 className="font-display text-3xl md:text-4xl lg:text-5xl font-bold tracking-tightest leading-[1.05]">
          Hi {firstName}, welcome to your{" "}
          <span className="text-brand-gradient">HireJays journey</span>.
        </h1>
        <p className="mt-3 text-sm md:text-base text-muted-foreground max-w-2xl">
          You're applying for{" "}
          <span className="font-medium text-foreground">{currentCandidate.appliedFor}</span>.
          You've cleared {stageIdx} of {PIPELINE_STAGES.length} stages.
        </p>
      </div>

      {/* Urgent action card */}
      {urgentAction && (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
          className="relative overflow-hidden rounded-2xl border border-amber-300/50 bg-gradient-to-br from-amber-50 to-amber-50/30 dark:from-amber-950/40 dark:to-amber-950/10 dark:border-amber-700/40 p-5 md:p-6"
        >
          <div className="absolute inset-0 bg-dots opacity-[0.06] pointer-events-none" />
          <div className="relative flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex gap-4">
              <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-amber-500 text-white shadow-soft">
                <AlertCircle className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <div className="text-[10px] uppercase tracking-wider font-semibold text-amber-700 dark:text-amber-400">
                  Action required
                </div>
                <div className="font-display text-lg md:text-xl font-bold tracking-tight mt-0.5">
                  {urgentAction.title}
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  Due {urgentAction.due}
                </div>
              </div>
            </div>
            <Button size="lg" className="shrink-0 bg-amber-600 hover:bg-amber-700 text-white border-0">
              Confirm slot <ArrowRight className="ml-1 h-4 w-4" />
            </Button>
          </div>
        </motion.div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-[1fr_1.05fr] gap-8">
        {/* Vertical step indicator */}
        <Card className="border-border/70">
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-5">
              <h2 className="font-display text-base font-bold">Your journey</h2>
              <Badge variant="outline" className="text-[10px]">
                {Math.round(((stageIdx + 1) / PIPELINE_STAGES.length) * 100)}% complete
              </Badge>
            </div>

            <ol className="relative space-y-1.5">
              {PIPELINE_STAGES.map((s, i) => {
                const meta = stageMeta[s];
                const done = i < stageIdx;
                const current = i === stageIdx;
                const Icon = meta.Icon;

                return (
                  <li key={s} className="relative flex gap-3 py-2">
                    {/* Vertical connector line */}
                    {i < PIPELINE_STAGES.length - 1 && (
                      <span
                        className={cn(
                          "absolute left-[14px] top-8 h-[calc(100%+0px)] w-px",
                          done ? "bg-primary" : "bg-border",
                        )}
                        aria-hidden
                      />
                    )}
                    {/* Node */}
                    <div
                      className={cn(
                        "relative grid h-7 w-7 place-items-center rounded-full shrink-0 z-10 transition-all",
                        done && "bg-primary text-primary-foreground",
                        current && "bg-card ring-2 ring-primary text-primary",
                        !done && !current && "bg-muted text-muted-foreground border border-border",
                      )}
                    >
                      {done ? (
                        <CheckCircle2 className="h-3.5 w-3.5" />
                      ) : current ? (
                        <Icon className="h-3.5 w-3.5" />
                      ) : (
                        <Circle className="h-3 w-3" />
                      )}
                      {current && (
                        <span className="absolute inset-0 rounded-full ring-2 ring-primary/30 brand-ping" />
                      )}
                    </div>
                    {/* Label */}
                    <div className="min-w-0 flex-1 pb-1">
                      <div
                        className={cn(
                          "text-sm font-medium leading-tight flex items-center gap-2",
                          current && "text-foreground font-semibold",
                          done && "text-foreground/80",
                          !done && !current && "text-muted-foreground",
                        )}
                      >
                        {meta.label}
                        {current && (
                          // Pulsing indigo dot — reinforces the ring on the
                          // node itself so the active stage is unmissable.
                          <span className="relative inline-flex h-2 w-2 shrink-0" aria-hidden>
                            <span className="absolute inline-flex h-full w-full rounded-full bg-primary opacity-60 animate-ping" />
                            <span className="relative inline-flex h-2 w-2 rounded-full bg-primary" />
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] mt-0.5">
                        {done && (
                          <span className="text-muted-foreground">Cleared</span>
                        )}
                        {current && (
                          <span className="font-semibold text-primary">
                            ← Take this round now
                          </span>
                        )}
                        {!done && !current && (
                          <span className="text-muted-foreground">Upcoming</span>
                        )}
                      </div>
                    </div>
                  </li>
                );
              })}
            </ol>
          </CardContent>
        </Card>

        {/* Past results + upcoming */}
        <div className="space-y-4">
          <Card className="border-border/70">
            <CardContent className="p-6">
              <h2 className="font-display text-base font-bold mb-4">Past results</h2>
              <div className="space-y-2.5">
                {currentCandidate.pastResults.map((r) => (
                  <div
                    key={r.round}
                    className="flex items-center justify-between gap-3 rounded-lg border border-border/60 bg-muted/30 px-4 py-3 transition-colors hover:bg-muted/60"
                  >
                    <div className="min-w-0">
                      <div className="text-sm font-medium">{r.round} round</div>
                      <div className="text-[11px] text-muted-foreground mt-0.5">
                        Evaluated by {r.evaluator}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <Badge variant="success" className="text-[10px]">
                        {r.status}
                      </Badge>
                      <ScoreBadge score={Math.round((r.score / r.total) * 100)} withDot />
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card className="border-border/70">
            <CardContent className="p-6">
              <h2 className="font-display text-base font-bold mb-4">Upcoming</h2>
              {currentCandidate.upcomingEvents.map((e) => (
                <div
                  key={e.id}
                  className="rounded-lg border border-primary/20 bg-primary/[0.04] p-4"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="font-medium text-sm">{e.title}</div>
                      <div className="mt-1.5 flex items-center gap-3 text-xs text-muted-foreground">
                        <span className="flex items-center gap-1.5">
                          <Calendar className="h-3 w-3" /> {e.when}
                        </span>
                        <span className="flex items-center gap-1.5">
                          <Video className="h-3 w-3" /> {e.mode}
                        </span>
                      </div>
                    </div>
                    <Button size="sm" variant="default" className="gap-1.5">
                      Join <ArrowRight className="h-3 w-3" />
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Quick links — only the current round is unlocked. Documents stays
          accessible (it is not a gated assessment). Future rounds show a
          lock + the recruiter-handoff explainer text. */}
      <div>
        <div className="text-[11px] uppercase tracking-wider font-semibold text-muted-foreground mb-3">
          Jump to
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {[
            {
              href: "/portal/round/mcq",
              title: "MCQ test",
              subtitle: "30 questions · 30 min",
              Icon: FileText,
              stage: "MCQ" as PipelineStage,
            },
            {
              href: "/portal/round/coding",
              title: "Coding test",
              subtitle: "2 problems · 90 min",
              Icon: Code2,
              stage: "Coding" as PipelineStage,
            },
            {
              href: "/portal/documents",
              title: "Documents",
              subtitle: "3 of 5 verified",
              Icon: Clock,
              stage: null,
            },
          ].map((q) => {
            const stageIndex = q.stage ? PIPELINE_STAGES.indexOf(q.stage) : -1;
            const completed = stageIndex !== -1 && stageIndex < stageIdx;
            const isCurrent = stageIndex !== -1 && stageIndex === stageIdx;
            // Always-allowed (documents) OR the current stage OR a stage
            // the candidate has already cleared (so they can review their
            // submission). Future stages are locked.
            const locked = q.stage !== null && !isCurrent && !completed;

            const cardInner = (
              <Card
                className={cn(
                  "group h-full border-border/70 transition-colors",
                  locked
                    ? "opacity-60 bg-muted/30"
                    : "hover:border-primary/40 hover:shadow-elevated",
                  isCurrent && "border-primary/50 bg-primary/[0.04]",
                )}
              >
                <CardContent className="p-4 flex items-center gap-3">
                  <div
                    className={cn(
                      "grid h-9 w-9 place-items-center rounded-lg transition-colors",
                      locked
                        ? "bg-muted text-muted-foreground"
                        : isCurrent
                          ? "bg-primary/15 text-primary"
                          : "bg-muted text-muted-foreground group-hover:bg-primary/10 group-hover:text-primary",
                    )}
                  >
                    {locked ? (
                      <Lock className="h-4 w-4" />
                    ) : (
                      <q.Icon className="h-4 w-4" />
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-medium flex items-center gap-1.5">
                      {q.title}
                      {isCurrent && (
                        <span className="text-[9px] uppercase tracking-wider font-bold text-primary bg-primary/10 px-1.5 py-0.5 rounded-sm">
                          Now
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] text-muted-foreground mt-0.5">
                      {locked
                        ? "Locked · recruiter will unlock when ready"
                        : q.subtitle}
                    </div>
                  </div>
                  {!locked && (
                    <ArrowRight className="h-3.5 w-3.5 text-muted-foreground group-hover:text-foreground group-hover:translate-x-0.5 transition-all" />
                  )}
                </CardContent>
              </Card>
            );

            if (locked) {
              return (
                <div
                  key={q.href}
                  aria-disabled="true"
                  title="Locked — your recruiter will unlock this when ready."
                  className="cursor-not-allowed"
                >
                  {cardInner}
                </div>
              );
            }
            return (
              <Link key={q.href} href={q.href}>
                {cardInner}
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
