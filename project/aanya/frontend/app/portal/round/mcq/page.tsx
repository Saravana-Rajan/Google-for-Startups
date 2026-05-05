"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import {
  Clock,
  Send,
  ChevronLeft,
  ChevronRight,
  Flag,
  Loader2,
} from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { useFetchTest, useSubmitMCQ, isMcqTest } from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import { mcqQuestions as mockQuestions } from "@/lib/mock-data";
import type { MCQResponse, MCQTest } from "@/lib/types";
import { cn } from "@/lib/utils";

const FALLBACK_DURATION = 30 * 60;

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

  const test: MCQTest | undefined =
    data && isMcqTest(data) ? data : apiUnreachable ? buildMockTest(roundId) : undefined;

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
              ? "Aanya backend is unreachable — your answers were saved locally."
              : err.message
            : "Submission failed. Please try again.";
        toast.error(msg);
      }
    },
    [answers, router, submitMcq, test]
  );

  if (isLoading && !test) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin" /> Loading your test…
      </div>
    );
  }

  if (!test) {
    return (
      <div className="space-y-4">
        <ApiStatusBanner show />
        <Card>
          <CardContent className="p-12 text-center">
            <p className="text-sm text-muted-foreground">
              We couldn&apos;t load your test. Please check your invite link or
              try again in a minute.
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const q = test.questions[currentIdx];
  const answeredCount = Object.keys(answers).length;
  const progressPct =
    test.questions.length === 0 ? 0 : (answeredCount / test.questions.length) * 100;
  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");
  const lowTime = secondsLeft < 5 * 60;

  const onSelect = (val: string) => {
    setAnswers((prev) => ({ ...prev, [q.id]: parseInt(val, 10) }));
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
    <div className="space-y-4 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      {/* Top timer bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-lg border bg-card p-4">
        <div>
          <div className="text-xs text-muted-foreground">
            MCQ Round · {test.job_title}
          </div>
          <div className="text-base font-semibold mt-0.5">
            Question {currentIdx + 1} of {test.questions.length}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div
            className={cn(
              "flex items-center gap-2 rounded-lg border px-3 py-1.5 font-mono tabular-nums",
              lowTime
                ? "border-rose-300 bg-rose-50 text-rose-700 dark:bg-rose-950/30 dark:text-rose-300"
                : "border-border bg-muted/50"
            )}
            aria-live="polite"
            aria-label="Time remaining"
          >
            <Clock className="h-4 w-4" />
            <span className="font-semibold">
              {mm}:{ss}
            </span>
          </div>
          <Button
            onClick={onSubmit}
            className="gap-1.5"
            disabled={submitMcq.isPending}
          >
            {submitMcq.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            Submit Test
          </Button>
        </div>
      </div>

      <Progress value={progressPct} />

      <div className="grid grid-cols-1 lg:grid-cols-[1fr_280px] gap-4">
        {/* Question */}
        <Card>
          <CardContent className="p-6 space-y-6">
            <div className="flex items-start justify-between gap-3">
              <div>
                <Badge variant="outline">Question {q.id}</Badge>
                <h2 className="mt-3 text-lg font-semibold leading-relaxed">
                  {q.prompt}
                </h2>
              </div>
              <Button
                variant={flagged.has(q.id) ? "default" : "outline"}
                size="sm"
                onClick={toggleFlag}
                className="gap-1.5 shrink-0"
              >
                <Flag className="h-3.5 w-3.5" />
                {flagged.has(q.id) ? "Flagged" : "Flag"}
              </Button>
            </div>

            <RadioGroup
              value={answers[q.id]?.toString()}
              onValueChange={onSelect}
              className="space-y-2"
            >
              {q.options.map((opt, i) => {
                const selected = answers[q.id] === i;
                return (
                  <Label
                    key={i}
                    htmlFor={`opt-${q.id}-${i}`}
                    className={cn(
                      "flex items-start gap-3 rounded-lg border p-4 cursor-pointer transition-colors",
                      selected ? "border-primary bg-primary/5" : "hover:bg-muted/50"
                    )}
                  >
                    <RadioGroupItem
                      id={`opt-${q.id}-${i}`}
                      value={i.toString()}
                      className="mt-0.5"
                    />
                    <span className="text-sm leading-relaxed">{opt}</span>
                  </Label>
                );
              })}
            </RadioGroup>

            <Separator />

            <div className="flex items-center justify-between">
              <Button
                variant="outline"
                onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                disabled={currentIdx === 0}
                className="gap-1.5"
              >
                <ChevronLeft className="h-4 w-4" /> Previous
              </Button>
              <Button
                onClick={() =>
                  setCurrentIdx((i) =>
                    Math.min(test.questions.length - 1, i + 1)
                  )
                }
                disabled={currentIdx === test.questions.length - 1}
                className="gap-1.5"
              >
                Next <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Question navigator */}
        <Card>
          <CardContent className="p-4">
            <h3 className="text-sm font-semibold mb-3">Questions</h3>
            <div className="grid grid-cols-6 gap-1.5">
              {test.questions.map((mq, i) => {
                const isCurrent = i === currentIdx;
                const isAnswered = answers[mq.id] !== undefined;
                const isFlagged = flagged.has(mq.id);
                return (
                  <button
                    key={mq.id}
                    onClick={() => setCurrentIdx(i)}
                    aria-label={`Go to question ${mq.id}${
                      isAnswered ? ", answered" : ""
                    }${isFlagged ? ", flagged" : ""}`}
                    className={cn(
                      "relative grid h-9 place-items-center rounded text-xs font-medium transition-all",
                      isCurrent &&
                        "ring-2 ring-primary ring-offset-1 ring-offset-background",
                      isAnswered
                        ? "bg-emerald-500 text-white hover:bg-emerald-600"
                        : "bg-muted text-foreground hover:bg-muted/70"
                    )}
                  >
                    {mq.id}
                    {isFlagged && (
                      <span className="absolute -top-1 -right-1 h-2 w-2 rounded-full bg-amber-500" />
                    )}
                  </button>
                );
              })}
            </div>

            <Separator className="my-4" />

            <div className="space-y-1.5 text-xs">
              <Legend
                color="bg-emerald-500"
                label={`Answered (${answeredCount})`}
              />
              <Legend
                color="bg-muted"
                label={`Unanswered (${test.questions.length - answeredCount})`}
              />
              <Legend
                color="bg-amber-500"
                label={`Flagged (${flagged.size})`}
                dot
              />
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function Legend({ color, label, dot }: { color: string; label: string; dot?: boolean }) {
  return (
    <div className="flex items-center gap-2 text-muted-foreground">
      <span
        className={cn(dot ? "h-2 w-2 rounded-full" : "h-3 w-3 rounded", color)}
      />
      {label}
    </div>
  );
}

export default function MCQPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading…
        </div>
      }
    >
      <MCQPageInner />
    </Suspense>
  );
}
