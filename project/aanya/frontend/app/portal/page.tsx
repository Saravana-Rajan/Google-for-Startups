import Link from "next/link";
import { CheckCircle2, Circle, Clock, Calendar, Video, ArrowRight, AlertCircle } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { currentCandidate, PIPELINE_STAGES } from "@/lib/mock-data";
import { cn } from "@/lib/utils";

export default function PortalHomePage() {
  const stageIdx = PIPELINE_STAGES.indexOf(currentCandidate.currentStage);
  const progressPct = ((stageIdx + 1) / PIPELINE_STAGES.length) * 100;

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
          Welcome back, {currentCandidate.name.split(" ")[0]}
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {currentCandidate.appliedFor}
        </p>
      </div>

      {/* Stage card */}
      <Card className="border-primary/30 bg-gradient-to-br from-primary/[0.04] to-transparent">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardDescription className="text-xs uppercase tracking-wide font-semibold">
              Your current stage
            </CardDescription>
            <Badge variant="default">{currentCandidate.currentStage}</Badge>
          </div>
          <CardTitle className="text-2xl mt-2">
            You&apos;re in the {currentCandidate.currentStage} round.
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            You&apos;ve cleared {stageIdx} of {PIPELINE_STAGES.length} stages. Keep going — you&apos;re almost there.
          </p>
          <Progress value={progressPct} className="mt-4 h-2" />
          <div className="mt-4 flex flex-wrap gap-1.5">
            {PIPELINE_STAGES.map((s, i) => {
              const done = i < stageIdx;
              const current = i === stageIdx;
              return (
                <div
                  key={s}
                  className={cn(
                    "flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium",
                    done && "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300",
                    current && "bg-primary/15 text-primary ring-1 ring-primary/30",
                    !done && !current && "bg-muted text-muted-foreground"
                  )}
                >
                  {done ? <CheckCircle2 className="h-3 w-3" /> : <Circle className="h-3 w-3" />}
                  {s}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Action items */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Action items</CardTitle>
            <CardDescription>Things we need from you</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {currentCandidate.actionItems.map((a) => (
              <div
                key={a.id}
                className={cn(
                  "flex items-start gap-3 rounded-lg border p-3 transition-colors",
                  a.urgent && "border-amber-300 bg-amber-50 dark:bg-amber-950/20 dark:border-amber-800"
                )}
              >
                {a.urgent ? (
                  <AlertCircle className="h-4 w-4 text-amber-600 mt-0.5 shrink-0" />
                ) : (
                  <Clock className="h-4 w-4 text-muted-foreground mt-0.5 shrink-0" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-sm">{a.title}</div>
                  <div className="text-xs text-muted-foreground mt-0.5">{a.due}</div>
                </div>
                <Button size="sm" variant={a.urgent ? "default" : "outline"} asChild>
                  <Link href={a.id === "act-2" ? "/portal/documents" : "#"}>
                    Complete
                  </Link>
                </Button>
              </div>
            ))}
          </CardContent>
        </Card>

        {/* Upcoming events */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Upcoming events</CardTitle>
            <CardDescription>Interviews and meetings</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {currentCandidate.upcomingEvents.map((e) => (
              <div key={e.id} className="rounded-lg border p-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="font-medium text-sm">{e.title}</div>
                    <div className="mt-1 flex items-center gap-3 text-xs text-muted-foreground">
                      <span className="flex items-center gap-1"><Calendar className="h-3 w-3" /> {e.when}</span>
                      <span className="flex items-center gap-1"><Video className="h-3 w-3" /> {e.mode}</span>
                    </div>
                  </div>
                  <Button size="sm" variant="outline" className="gap-1.5">
                    Join <ArrowRight className="h-3 w-3" />
                  </Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Quick links */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <Link href="/portal/round/mcq">
          <Card className="hover:border-primary/40">
            <CardContent className="p-4">
              <div className="text-sm font-medium">MCQ Test</div>
              <div className="text-xs text-muted-foreground mt-1">30 questions · 30 min</div>
            </CardContent>
          </Card>
        </Link>
        <Link href="/portal/round/coding">
          <Card className="hover:border-primary/40">
            <CardContent className="p-4">
              <div className="text-sm font-medium">Coding Test</div>
              <div className="text-xs text-muted-foreground mt-1">2 problems · 90 min</div>
            </CardContent>
          </Card>
        </Link>
        <Link href="/portal/documents">
          <Card className="hover:border-primary/40">
            <CardContent className="p-4">
              <div className="text-sm font-medium">Documents</div>
              <div className="text-xs text-muted-foreground mt-1">3 of 5 verified</div>
            </CardContent>
          </Card>
        </Link>
      </div>
    </div>
  );
}
