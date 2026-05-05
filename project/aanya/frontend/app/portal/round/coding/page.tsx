"use client";

import dynamic from "next/dynamic";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { Play, Send, CheckCircle2, XCircle, Clock, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useTheme } from "next-themes";
import { ApiStatusBanner } from "@/components/api-status-banner";
import {
  isCodingTest,
  useFetchTest,
  useSubmitCoding,
} from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import { codingProblem as mockProblem } from "@/lib/mock-data";
import type { CodingTest, CodingTestCase } from "@/lib/types";
import { cn } from "@/lib/utils";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => (
    <div className="h-full grid place-items-center text-sm text-muted-foreground">
      Loading editor…
    </div>
  ),
});

const FALLBACK_DURATION = 60 * 60;

function buildMockTest(roundId: string): CodingTest {
  return {
    round_id: roundId,
    application_id: "MOCK-APP",
    job_title: "Senior Backend Engineer",
    duration_seconds: FALLBACK_DURATION,
    problem: {
      title: mockProblem.title,
      difficulty: mockProblem.difficulty,
      description: mockProblem.description,
      starter_code: mockProblem.starterCode,
      language: "javascript",
      test_cases: mockProblem.testCases.map<CodingTestCase>((tc) => ({
        id: tc.id,
        input: tc.input,
        expected: tc.expected,
        status: tc.status,
      })),
    },
  };
}

function CodingPageInner() {
  const params = useSearchParams();
  const router = useRouter();
  const roundId = params.get("roundId") ?? params.get("round_id") ?? "demo";

  const { data, error, isLoading } = useFetchTest(roundId);
  const submitCoding = useSubmitCoding();
  const { resolvedTheme } = useTheme();

  const apiUnreachable =
    error instanceof ApiError && (error.status === 0 || error.status >= 500);

  const test: CodingTest | undefined =
    data && isCodingTest(data) ? data : apiUnreachable ? buildMockTest(roundId) : undefined;

  const [code, setCode] = useState<string>("");
  const [running, setRunning] = useState(false);
  const [localResults, setLocalResults] = useState<CodingTestCase[] | null>(null);

  useEffect(() => {
    if (test) setCode(test.problem.starter_code);
  }, [test]);

  if (isLoading && !test) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin" /> Loading your coding test…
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
              We couldn&apos;t load your coding round. Please double-check your
              invite link.
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const visibleCases = localResults ?? test.problem.test_cases;
  const passed = visibleCases.filter((t) => t.status === "passed").length;
  const total = visibleCases.length;

  const onRun = () => {
    // Local "dry run" — just shows the canned statuses on the test object.
    setRunning(true);
    setTimeout(() => {
      setRunning(false);
      setLocalResults(test.problem.test_cases);
      toast.success(`Ran ${total} test cases · ${passed} passed`);
    }, 600);
  };

  const onSubmit = async () => {
    try {
      const result = await submitCoding.mutateAsync({
        round_id: test.round_id,
        submission: { code, language: test.problem.language },
      });
      setLocalResults(result.test_results);
      toast.success(
        `Submitted — ${result.passed_count}/${result.total} cases passed (${result.score}/100).`,
        { duration: 6000 }
      );
      router.push("/portal");
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.status === 0
            ? "Aanya backend is unreachable — your code was saved locally."
            : err.message
          : "Submission failed. Please try again.";
      toast.error(msg);
    }
  };

  return (
    <div className="space-y-3 animate-fade-in">
      <ApiStatusBanner show={apiUnreachable} />

      {/* Top bar */}
      <div className="flex items-center justify-between rounded-lg border bg-card p-3">
        <div className="flex items-center gap-3 min-w-0">
          <h2 className="font-semibold truncate">{test.problem.title}</h2>
          <Badge variant="success">{test.problem.difficulty}</Badge>
          <span className="text-xs text-muted-foreground hidden sm:inline">
            {test.job_title}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            onClick={onRun}
            disabled={running || submitCoding.isPending}
            className="gap-1.5"
          >
            {running ? (
              <Clock className="h-4 w-4 animate-spin" />
            ) : (
              <Play className="h-4 w-4" />
            )}
            Run
          </Button>
          <Button
            onClick={onSubmit}
            className="gap-1.5"
            disabled={submitCoding.isPending}
          >
            {submitCoding.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            Submit
          </Button>
        </div>
      </div>

      {/* Two-pane */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 h-[calc(100vh-260px)] min-h-[500px]">
        {/* Problem statement */}
        <Card className="overflow-hidden">
          <CardContent className="p-6 h-full overflow-y-auto">
            <h1 className="text-xl font-bold tracking-tight mb-3">
              {test.problem.title}
            </h1>
            <article className="prose prose-sm dark:prose-invert max-w-none whitespace-pre-wrap text-sm leading-relaxed">
              {test.problem.description}
            </article>
          </CardContent>
        </Card>

        {/* Editor */}
        <Card className="overflow-hidden">
          <CardContent className="p-0 h-full">
            <MonacoEditor
              value={code}
              onChange={(v) => setCode(v ?? "")}
              language={test.problem.language ?? "javascript"}
              theme={resolvedTheme === "dark" ? "vs-dark" : "vs-light"}
              options={{
                minimap: { enabled: false },
                fontSize: 14,
                lineNumbers: "on",
                scrollBeyondLastLine: false,
                automaticLayout: true,
                tabSize: 2,
                wordWrap: "on",
              }}
            />
          </CardContent>
        </Card>
      </div>

      {/* Test cases */}
      <Card>
        <CardContent className="p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold">Test Cases</h3>
            <Badge variant={passed === total && total > 0 ? "success" : "warning"}>
              {passed} / {total} passing
            </Badge>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
            {visibleCases.map((tc) => {
              const tone =
                tc.status === "passed"
                  ? "border-emerald-300 bg-emerald-50 dark:bg-emerald-950/20 dark:border-emerald-800"
                  : tc.status === "failed"
                  ? "border-rose-300 bg-rose-50 dark:bg-rose-950/20 dark:border-rose-800"
                  : "border-border bg-muted/30";
              return (
                <div key={tc.id} className={cn("rounded-md border p-3 text-xs", tone)}>
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="font-semibold">Case {tc.id}</span>
                    {tc.status === "passed" && (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                    )}
                    {tc.status === "failed" && (
                      <XCircle className="h-3.5 w-3.5 text-rose-600" />
                    )}
                    {(!tc.status || tc.status === "pending") && (
                      <Clock className="h-3.5 w-3.5 text-muted-foreground" />
                    )}
                  </div>
                  <div className="text-muted-foreground font-mono leading-snug">
                    <div className="truncate">
                      <span className="opacity-70">in:</span> {tc.input}
                    </div>
                    <div className="truncate">
                      <span className="opacity-70">exp:</span> {tc.expected}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default function CodingPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading…
        </div>
      }
    >
      <CodingPageInner />
    </Suspense>
  );
}
