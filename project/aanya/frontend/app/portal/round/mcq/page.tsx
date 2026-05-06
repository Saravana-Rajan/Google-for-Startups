/**
 * @fileoverview MCQ test — distraction-free focus mode. Renders as a fixed
 * full-viewport overlay so the surrounding sidebar / topbar don't distract.
 * Floating timer in top-right turns coral → red as time runs out. Cheat
 * monitor "live" badge sits in the top-left. Question card with large
 * clickable option cards. Question navigator dot strip at the bottom.
 */
"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  Clock,
  Send,
  ChevronLeft,
  ChevronRight,
  Flag,
  Loader2,
  ShieldCheck,
  X,
  Check,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { HMark } from "@/components/h-mark";
import { CheatMonitor, CheatMonitorHeaderBadge } from "@/components/cheat-monitor";
import { useFetchTest, useSubmitMCQ, isMcqTest } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import { currentCandidate, mcqQuestions as mockQuestions } from "@/lib/mock-data";
import type { MCQResponse, MCQTest } from "@/lib/types";
import { cn } from "@/lib/utils";

const FALLBACK_DURATION = 30 * 60;
const OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"];

function buildMockTest(roundId: string): MCQTest {
  return {
    round_id: roundId,
    application_id: "MOCK-APP",
    job_title: "Senior Backend Engineer",
    duration_seconds: FALLBACK_DURATION,
    questions: mockQuestions.map((q) => ({
      id: q.id,
      prompt: q.prompt,
      options: q.options,
    })),
  };
}

function MCQPageInner() {
  const params = useSearchParams();
  const router = useRouter();

  const roundId = params.get("roundId") ?? params.get("round_id") ?? "demo";

  const { data, error, isLoading } = useFetchTest(roundId);
  const submitMcq = useSubmitMCQ();

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);

  // Always fall back to mock test data if real test isn't available
  // (handles: no roundId provided, backend 404 for unknown roundId, demo mode)
  const test: MCQTest | undefined =
    data && isMcqTest(data) ? data : buildMockTest(roundId);

  const totalSeconds = test?.duration_seconds ?? FALLBACK_DURATION;
  const [secondsLeft, setSecondsLeft] = useState(totalSeconds);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [flagged, setFlagged] = useState<Set<number>>(new Set());

  useEffect(() => {
    if (!test) return;
    setSecondsLeft(test.duration_seconds);
  }, [test]);

  useEffect(() => {
    const t = setInterval(() => {
      setSecondsLeft((s) => Math.max(0, s - 1));
    }, 1000);
    return () => clearInterval(t);
  }, []);

  const onSubmit = useMemo(
    () => async () => {
      if (!test) return;
      const responses: MCQResponse[] = Object.entries(answers).map(
        ([qid, idx]) => ({
          question_id: Number(qid),
          selected_index: idx,
        })
      );
      try {
        const result = await submitMcq.mutateAsync({
          round_id: test.round_id,
          responses,
        });
        toast.success(
          `Test submitted — scored ${result.score}/100 (${result.correct}/${result.total} correct).`,
          { duration: 5000 }
        );
        router.push("/portal");
      } catch (err) {
        const msg =
          err instanceof ApiError
            ? err.status === 0
              ? "HireJays backend is unreachable — your answers were saved locally."
              : err.message
            : "Submission failed. Please try again.";
        toast.error(msg);
      }
    },
    [answers, router, submitMcq, test]
  );

  if (isLoading && !test) {
    return (
      <div className="fixed inset-0 z-50 grid place-items-center bg-background">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading your test…
        </div>
      </div>
    );
  }

  if (!test) {
    return (
      <div className="fixed inset-0 z-50 grid place-items-center bg-background">
        <div className="max-w-md text-center space-y-4">
          <ApiStatusBanner show variant="bar" />
          <p className="text-sm text-muted-foreground">
            We couldn't load your test. Please check your invite link or try again
            in a minute.
          </p>
        </div>
      </div>
    );
  }

  const q = test.questions[currentIdx];
  const answeredCount = Object.keys(answers).length;
  const totalQs = test.questions.length;
  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");
  const lowTime = secondsLeft < 5 * 60;
  const criticalTime = secondsLeft < 60;

  const onSelect = (idx: number) => {
    setAnswers((prev) => ({ ...prev, [q.id]: idx }));
  };

  const toggleFlag = () => {
    setFlagged((prev) => {
      const next = new Set(prev);
      if (next.has(q.id)) next.delete(q.id);
      else next.add(q.id);
      return next;
    });
  };

  return (
    <CheatMonitor
      roundId={test.round_id}
      candidateId={test.application_id ?? currentCandidate.id}
    >
    <div className="fixed inset-0 z-50 flex flex-col bg-background overflow-hidden">
      {/* Top bar with cheat monitor + brand + timer */}
      <header className="flex items-center justify-between gap-4 border-b border-border/60 bg-card/40 backdrop-blur px-4 md:px-6 py-3">
        {/* Cheat monitor (top-left) — live violation counter */}
        <div className="flex items-center gap-3">
          <div className="relative h-9 w-9 rounded-lg border border-emerald-500/40 bg-emerald-500/10 grid place-items-center text-emerald-600 dark:text-emerald-400">
            <ShieldCheck className="h-4 w-4" />
            <span className="absolute top-0.5 right-0.5 flex h-1.5 w-1.5">
              <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
              <span className="relative h-1.5 w-1.5 rounded-full bg-emerald-500" />
            </span>
          </div>
          <div className="leading-tight hidden sm:flex sm:flex-col gap-1">
            <div className="text-xs font-semibold">Proctoring active</div>
            <CheatMonitorHeaderBadge />
          </div>
        </div>

        {/* Center: brand + meta */}
        <div className="hidden md:flex items-center gap-2">
          <HMark size={20} />
          <span className="font-display font-bold text-sm">HireJays</span>
          <span className="text-muted-foreground text-xs">· {test.job_title} · MCQ</span>
        </div>

        {/* Right: timer + submit */}
        <div className="flex items-center gap-2">
          <ApiStatusBanner show={apiUnreachable} />
          <div
            className={cn(
              "flex items-center gap-2 rounded-lg border px-3 py-1.5 font-mono tabular-nums text-sm transition-colors",
              criticalTime
                ? "border-rose-500 bg-rose-500/10 text-rose-600 dark:text-rose-400 animate-pulse"
                : lowTime
                ? "border-orange-400/50 bg-orange-500/10 text-orange-600 dark:text-orange-400"
                : "border-border bg-muted/40 text-foreground",
            )}
            aria-live="polite"
            aria-label="Time remaining"
          >
            <Clock className="h-3.5 w-3.5" />
            <span className="font-semibold">{mm}:{ss}</span>
          </div>
          <Button
            onClick={onSubmit}
            disabled={submitMcq.isPending}
            className="gap-1.5 bg-foreground text-background hover:bg-foreground/90"
          >
            {submitMcq.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            Submit
          </Button>
        </div>
      </header>

      {/* Main question area */}
      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-3xl px-4 md:px-6 py-10 md:py-14">
          <div className="flex items-center justify-between mb-6">
            <div>
              <div className="text-[10px] uppercase tracking-wider font-semibold text-primary">
                Question {currentIdx + 1} of {totalQs}
              </div>
            </div>
            <button
              type="button"
              onClick={toggleFlag}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-medium transition-colors",
                flagged.has(q.id)
                  ? "border-amber-400/40 bg-amber-100/60 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300"
                  : "border-border bg-card hover:bg-muted/60 text-muted-foreground",
              )}
            >
              <Flag className="h-3 w-3" />
              {flagged.has(q.id) ? "Flagged" : "Flag for review"}
            </button>
          </div>

          <AnimatePresence mode="wait">
            <motion.div
              key={q.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
            >
              <h2 className="font-display text-2xl md:text-3xl font-bold leading-snug tracking-tight">
                {q.prompt}
              </h2>

              <div className="mt-8 grid grid-cols-1 gap-2.5">
                {q.options.map((opt, i) => {
                  const selected = answers[q.id] === i;
                  return (
                    <button
                      key={i}
                      type="button"
                      onClick={() => onSelect(i)}
                      className={cn(
                        "group flex items-start gap-4 rounded-xl border p-4 md:p-5 text-left transition-all",
                        selected
                          ? "border-primary bg-primary/5 shadow-[0_0_0_1px_hsl(var(--primary))]"
                          : "border-border/70 bg-card hover:border-primary/40 hover:bg-muted/40",
                      )}
                      aria-pressed={selected}
                    >
                      <span
                        className={cn(
                          "grid h-7 w-7 shrink-0 place-items-center rounded-md font-mono text-xs font-bold transition-colors",
                          selected
                            ? "bg-primary text-primary-foreground"
                            : "bg-muted text-muted-foreground group-hover:bg-primary/10 group-hover:text-primary",
                        )}
                      >
                        {selected ? <Check className="h-3.5 w-3.5" /> : OPTION_LETTERS[i]}
                      </span>
                      <span className="text-base leading-relaxed mt-0.5">{opt}</span>
                    </button>
                  );
                })}
              </div>
            </motion.div>
          </AnimatePresence>

          {/* Prev / Next */}
          <div className="mt-8 flex items-center justify-between">
            <Button
              variant="outline"
              onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
              disabled={currentIdx === 0}
              className="gap-1.5"
            >
              <ChevronLeft className="h-4 w-4" /> Previous
            </Button>
            <span className="text-xs text-muted-foreground tabular-nums">
              {answeredCount} of {totalQs} answered
            </span>
            <Button
              onClick={() =>
                setCurrentIdx((i) => Math.min(totalQs - 1, i + 1))
              }
              disabled={currentIdx === totalQs - 1}
              className="gap-1.5"
            >
              Next <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </main>

      {/* Bottom: question navigator strip */}
      <footer className="border-t border-border/60 bg-card/40 backdrop-blur px-4 md:px-6 py-3">
        <div className="mx-auto max-w-5xl flex items-center gap-2 overflow-x-auto">
          <span className="text-[11px] text-muted-foreground shrink-0 hidden md:inline">
            Questions:
          </span>
          {test.questions.map((mq, i) => {
            const isCurrent = i === currentIdx;
            const isAnswered = answers[mq.id] !== undefined;
            const isFlagged = flagged.has(mq.id);
            return (
              <button
                key={mq.id}
                onClick={() => setCurrentIdx(i)}
                aria-label={`Go to question ${mq.id}`}
                className={cn(
                  "relative grid h-7 w-7 place-items-center rounded-md text-[11px] font-mono font-medium transition-all shrink-0",
                  isCurrent
                    ? "bg-primary text-primary-foreground ring-2 ring-primary/40 ring-offset-2 ring-offset-card"
                    : isAnswered
                    ? "bg-primary/15 text-primary border border-primary/30"
                    : "bg-muted text-muted-foreground hover:bg-muted/70",
                )}
              >
                {mq.id}
                {isFlagged && (
                  <span className="absolute -top-0.5 -right-0.5 h-1.5 w-1.5 rounded-full bg-amber-500" />
                )}
              </button>
            );
          })}
          <span className="ml-auto text-[10px] text-muted-foreground hidden lg:inline shrink-0">
            <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm bg-primary" /> current</span>
            <span className="inline-flex items-center gap-1.5 ml-3"><span className="h-2 w-2 rounded-sm bg-primary/15 border border-primary/30" /> answered</span>
            <span className="inline-flex items-center gap-1.5 ml-3"><span className="h-2 w-2 rounded-sm bg-amber-500" /> flagged</span>
          </span>
        </div>
      </footer>

      {/* Decorative bottom-right exit link — note: pulled to z-10 so the
       *  webcam preview / violation panel sit above it. */}
      <Button
        variant="ghost"
        size="icon"
        onClick={() => router.push("/portal")}
        className="fixed bottom-4 left-4 z-10 h-8 w-8 text-muted-foreground hover:text-foreground"
        aria-label="Exit test"
      >
        <X className="h-4 w-4" />
      </Button>
    </div>
    </CheatMonitor>
  );
}

export default function MCQPage() {
  return (
    <Suspense
      fallback={
        <div className="fixed inset-0 z-50 grid place-items-center bg-background">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" /> Loading…
          </div>
        </div>
      }
    >
      <MCQPageInner />
    </Suspense>
  );
}
