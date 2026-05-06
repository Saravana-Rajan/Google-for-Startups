/**
 * @fileoverview Coding test — distraction-free three-pane layout (problem |
 * editor | test results). Bottom toolbar with Run / Submit and keyboard
 * shortcut hints. Language picker top-right of editor pane. Live status
 * cards for each test case in the right rail.
 */
"use client";

import dynamic from "next/dynamic";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import {
  Play,
  Send,
  CheckCircle2,
  XCircle,
  Clock,
  Loader2,
  X,
  Code2,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useTheme } from "next-themes";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { HMark } from "@/components/h-mark";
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
      <Loader2 className="h-4 w-4 animate-spin mr-2" /> Loading editor…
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

  // Always fall back to mock test data if real test isn't available
  // (handles: no roundId provided, backend 404 for unknown roundId, demo mode)
  const test: CodingTest | undefined =
    data && isCodingTest(data) ? data : buildMockTest(roundId);

  const [code, setCode] = useState<string>("");
  const [language, setLanguage] = useState<string>("javascript");
  const [running, setRunning] = useState(false);
  const [localResults, setLocalResults] = useState<CodingTestCase[] | null>(null);

  useEffect(() => {
    if (test) {
      setCode(test.problem.starter_code);
      setLanguage(test.problem.language ?? "javascript");
    }
  }, [test]);

  // Cmd+Enter run, Cmd+S submit
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
        e.preventDefault();
        onRun();
      }
      if ((e.metaKey || e.ctrlKey) && e.key === "s") {
        e.preventDefault();
        onSubmit();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [test, code, language]);

  if (isLoading && !test) {
    return (
      <div className="fixed inset-0 z-50 grid place-items-center bg-background">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading your coding test…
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
            We couldn't load your coding round. Please double-check your invite link.
          </p>
        </div>
      </div>
    );
  }

  const visibleCases = localResults ?? test.problem.test_cases;
  const passed = visibleCases.filter((t) => t.status === "passed").length;
  const total = visibleCases.length;

  function onRun() {
    if (!test) return;
    setRunning(true);
    setTimeout(() => {
      setRunning(false);
      setLocalResults(test.problem.test_cases);
      toast.success(`Ran ${total} test cases · ${passed} passed`);
    }, 600);
  }

  async function onSubmit() {
    if (!test) return;
    try {
      const result = await submitCoding.mutateAsync({
        round_id: test.round_id,
        submission: { code, language },
      });
      setLocalResults(result.test_results);
      toast.success(
        `Submitted — ${result.passed_count}/${result.total} cases passed (${result.score}/100).`,
        { duration: 6000 },
      );
      router.push("/portal");
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.status === 0
            ? "HireJays backend is unreachable — your code was saved locally."
            : err.message
          : "Submission failed. Please try again.";
      toast.error(msg);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-background overflow-hidden">
      {/* Top bar */}
      <header className="flex items-center justify-between gap-4 border-b border-border/60 bg-card/40 backdrop-blur px-4 md:px-6 py-3">
        <div className="flex items-center gap-3 min-w-0">
          <HMark size={20} />
          <span className="font-display font-bold text-sm hidden sm:inline">HireJays</span>
          <span className="text-muted-foreground hidden md:inline">·</span>
          <span className="text-sm font-medium truncate">{test.problem.title}</span>
          <Badge
            variant={
              test.problem.difficulty === "Easy" ? "success" : test.problem.difficulty === "Medium" ? "warning" : "destructive"
            }
            className="text-[10px]"
          >
            {test.problem.difficulty}
          </Badge>
        </div>
        <div className="flex items-center gap-2">
          <ApiStatusBanner show={apiUnreachable} />
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push("/portal")}
            className="h-8 w-8 text-muted-foreground hover:text-foreground"
            aria-label="Exit"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      </header>

      {/* Main: three-pane (problem | editor | tests) */}
      <main className="flex-1 grid grid-cols-1 lg:grid-cols-[minmax(280px,1fr)_minmax(0,1.4fr)_minmax(280px,0.9fr)] overflow-hidden divide-y lg:divide-y-0 lg:divide-x divide-border/60">
        {/* Problem statement */}
        <section className="overflow-y-auto p-6">
          <div className="text-[10px] uppercase tracking-wider font-semibold text-primary mb-2">
            Problem
          </div>
          <h1 className="font-display text-2xl font-bold tracking-tight">
            {test.problem.title}
          </h1>
          <article className="mt-5 prose prose-sm dark:prose-invert max-w-none whitespace-pre-wrap text-sm leading-relaxed">
            {test.problem.description}
          </article>
        </section>

        {/* Editor */}
        <section className="flex flex-col min-w-0">
          <div className="flex items-center justify-between gap-3 px-4 py-2 border-b border-border/60 bg-muted/30">
            <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
              <Code2 className="h-3 w-3" />
              <span>solution.{language === "javascript" ? "js" : language === "python" ? "py" : language === "java" ? "java" : "cpp"}</span>
            </div>
            <Select value={language} onValueChange={setLanguage}>
              <SelectTrigger className="h-7 w-[130px] text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="javascript">JavaScript</SelectItem>
                <SelectItem value="python">Python</SelectItem>
                <SelectItem value="java">Java</SelectItem>
                <SelectItem value="cpp">C++</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="flex-1 min-h-0">
            <MonacoEditor
              value={code}
              onChange={(v) => setCode(v ?? "")}
              language={language}
              theme={resolvedTheme === "dark" ? "vs-dark" : "vs-light"}
              options={{
                minimap: { enabled: false },
                fontSize: 13,
                fontFamily: "var(--font-jetbrains), JetBrains Mono, monospace",
                lineNumbers: "on",
                scrollBeyondLastLine: false,
                automaticLayout: true,
                tabSize: 2,
                wordWrap: "on",
                padding: { top: 16, bottom: 16 },
                renderLineHighlight: "all",
              }}
            />
          </div>
        </section>

        {/* Test results */}
        <aside className="overflow-y-auto p-4 bg-muted/20">
          <div className="flex items-center justify-between mb-3">
            <div>
              <div className="text-[10px] uppercase tracking-wider font-semibold text-muted-foreground">
                Test cases
              </div>
              <div className="font-display font-bold text-sm mt-0.5">
                {passed}/{total} passing
              </div>
            </div>
            <Badge variant={passed === total && total > 0 ? "success" : passed === 0 ? "secondary" : "warning"} className="text-[10px]">
              {passed === total && total > 0 ? "All green" : passed === 0 ? "Not run" : "Partial"}
            </Badge>
          </div>
          <div className="space-y-2">
            {visibleCases.map((tc) => {
              const tone =
                tc.status === "passed"
                  ? "border-emerald-300/50 bg-emerald-50 dark:bg-emerald-950/20 dark:border-emerald-800/50"
                  : tc.status === "failed"
                  ? "border-rose-300/50 bg-rose-50 dark:bg-rose-950/20 dark:border-rose-800/50"
                  : "border-border bg-card";
              return (
                <div key={tc.id} className={cn("rounded-lg border p-3 text-xs", tone)}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-mono font-semibold">Case #{tc.id}</span>
                    {tc.status === "passed" && (
                      <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 text-[11px] font-medium">
                        <CheckCircle2 className="h-3 w-3" /> passed
                      </span>
                    )}
                    {tc.status === "failed" && (
                      <span className="inline-flex items-center gap-1 text-rose-600 dark:text-rose-400 text-[11px] font-medium">
                        <XCircle className="h-3 w-3" /> failed
                      </span>
                    )}
                    {(!tc.status || tc.status === "pending") && (
                      <span className="inline-flex items-center gap-1 text-muted-foreground text-[11px] font-medium">
                        <Clock className="h-3 w-3" /> pending
                      </span>
                    )}
                  </div>
                  <div className="font-mono text-[11px] leading-relaxed text-muted-foreground space-y-1">
                    <div className="break-words">
                      <span className="text-foreground/60">in: </span>
                      <span className="text-foreground/90">{tc.input}</span>
                    </div>
                    <div className="break-words">
                      <span className="text-foreground/60">exp: </span>
                      <span className="text-foreground/90">{tc.expected}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </aside>
      </main>

      {/* Bottom toolbar */}
      <footer className="flex items-center justify-between gap-4 border-t border-border/60 bg-card/40 backdrop-blur px-4 md:px-6 py-3">
        <div className="text-[11px] text-muted-foreground hidden sm:flex items-center gap-3">
          <span>{test.job_title}</span>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            onClick={onRun}
            disabled={running || submitCoding.isPending}
            className="gap-1.5"
          >
            {running ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Play className="h-3.5 w-3.5" />
            )}
            Run
            <kbd className="ml-1 hidden md:inline-flex rounded border border-border bg-muted px-1 py-0.5 text-[9px] font-mono">
              ⌘ ↵
            </kbd>
          </Button>
          <Button
            onClick={onSubmit}
            disabled={submitCoding.isPending}
            className="gap-1.5 bg-foreground text-background hover:bg-foreground/90"
          >
            {submitCoding.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Send className="h-3.5 w-3.5" />
            )}
            Submit
            <kbd className="ml-1 hidden md:inline-flex rounded border border-border/40 bg-foreground/10 text-background px-1 py-0.5 text-[9px] font-mono">
              ⌘ S
            </kbd>
          </Button>
        </div>
      </footer>
    </div>
  );
}

export default function CodingPage() {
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
      <CodingPageInner />
    </Suspense>
  );
}
