"use client";

/**
 * `<CheatViolationPanel>` is the candidate-facing live event log shown
 * top-right of every proctored test surface.
 *
 *   * Collapsed default: small pill ("Live · 0 events").
 *   * Expanded:          320px floating card with the running event log,
 *                        severity dots, filter chips, and a "What does
 *                        HireJays monitor?" footer link → policy modal.
 *
 * The panel is intentionally read-only — events flow in via the parent
 * `<CheatMonitor>` (see `useCheatMonitor()`). Keeping rendering passive
 * means the panel can be reused in HR review screens later by feeding it
 * the persisted event list from the backend.
 */

import { useMemo, useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  ClipboardCopy,
  Eye,
  HelpCircle,
  MonitorPlay,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import type { CheatEvent, CheatEventType } from "@/lib/cheat-detection";
import { cn } from "@/lib/utils";

export type CheatSeverity = "low" | "medium" | "high";

/**
 * Map every cheat event type → severity bucket. Higher-impact behaviours
 * (multiple_faces, paste, fullscreen exit, devtools) escalate to "high"
 * so the recruiter dashboard can sort by severity later.
 */
export function severityOf(type: CheatEventType): CheatSeverity {
  switch (type) {
    case "paste_detected":
    case "multiple_faces":
    case "dev_tools_open":
    case "fullscreen_exit":
      return "high";
    case "tab_switch":
    case "copy_detected":
    case "unusual_typing_burst":
    case "face_not_visible":
      return "medium";
    case "window_blur":
    case "right_click":
    case "no_audio_detected":
    default:
      return "low";
  }
}

/** Short human label for an event type — used in the panel rows. */
export function labelOf(type: CheatEventType): string {
  switch (type) {
    case "tab_switch":
      return "Tab switch";
    case "window_blur":
      return "Window blur";
    case "fullscreen_exit":
      return "Fullscreen exit";
    case "copy_detected":
      return "Copy attempt";
    case "paste_detected":
      return "Paste attempt";
    case "right_click":
      return "Right-click";
    case "dev_tools_open":
      return "DevTools open";
    case "unusual_typing_burst":
      return "Burst typing";
    case "face_not_visible":
      return "Face not visible";
    case "multiple_faces":
      return "Multiple faces";
    case "no_audio_detected":
      return "No audio";
    default:
      return type;
  }
}

const SEVERITY_DOT: Record<CheatSeverity, string> = {
  low: "bg-emerald-500",
  medium: "bg-amber-500",
  high: "bg-rose-500",
};

const SEVERITY_RING: Record<CheatSeverity, string> = {
  low: "ring-emerald-500/30",
  medium: "ring-amber-500/30",
  high: "ring-rose-500/40",
};

type FilterKey = "all" | "tab" | "clipboard" | "camera" | "other";

const FILTERS: { key: FilterKey; label: string }[] = [
  { key: "all", label: "All" },
  { key: "tab", label: "Tab switches" },
  { key: "clipboard", label: "Copy/paste" },
  { key: "camera", label: "Camera" },
  { key: "other", label: "Other" },
];

function matchesFilter(type: CheatEventType, filter: FilterKey): boolean {
  if (filter === "all") return true;
  if (filter === "tab") return type === "tab_switch" || type === "window_blur";
  if (filter === "clipboard") return type === "copy_detected" || type === "paste_detected";
  if (filter === "camera") return type === "face_not_visible" || type === "multiple_faces";
  return (
    type === "fullscreen_exit" ||
    type === "right_click" ||
    type === "dev_tools_open" ||
    type === "unusual_typing_burst" ||
    type === "no_audio_detected"
  );
}

function fmtTime(ts: number): string {
  return new Date(ts).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function describe(event: CheatEvent): string {
  const d = event.details ?? {};
  if (event.type === "tab_switch" && typeof d.hidden_ms === "number") {
    return `Hidden for ${(d.hidden_ms / 1000).toFixed(1)}s`;
  }
  if (event.type === "window_blur" && typeof d.blurred_ms === "number") {
    return `Blurred for ${(d.blurred_ms / 1000).toFixed(1)}s`;
  }
  if (event.type === "paste_detected" && typeof d.length === "number") {
    return `${d.length} characters pasted`;
  }
  if (event.type === "fullscreen_exit") {
    return d.reason === "user_exited" ? "Candidate exited fullscreen" : "Couldn't enter fullscreen";
  }
  if (event.type === "unusual_typing_burst" && typeof d.chars === "number") {
    return `${d.chars} keys in ${Math.round((d.window_ms as number) ?? 0)}ms`;
  }
  if (event.type === "multiple_faces" && typeof d.face_count === "number") {
    return `${d.face_count} faces detected`;
  }
  if (event.type === "face_not_visible" && d.reason === "permission_denied") {
    return "Webcam permission denied";
  }
  return "Recorded for HITL review";
}

export interface CheatViolationPanelProps {
  events: CheatEvent[];
  /** Render a "Simulate violation" dev-only button inside the panel. */
  onSimulate?: () => void;
  /** Show / hide the panel from the parent (e.g. only after consent). */
  hidden?: boolean;
}

export function CheatViolationPanel({
  events,
  onSimulate,
  hidden = false,
}: CheatViolationPanelProps) {
  const [expanded, setExpanded] = useState(false);
  const [filter, setFilter] = useState<FilterKey>("all");
  const [policyOpen, setPolicyOpen] = useState(false);

  const filtered = useMemo(
    () => events.filter((e) => matchesFilter(e.type, filter)).slice().reverse(),
    [events, filter],
  );

  const highestSeverity: CheatSeverity = useMemo(() => {
    let s: CheatSeverity = "low";
    for (const e of events) {
      const cur = severityOf(e.type);
      if (cur === "high") return "high";
      if (cur === "medium") s = "medium";
    }
    return s;
  }, [events]);

  if (hidden) return null;

  const count = events.length;
  const pillTone =
    count === 0
      ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
      : highestSeverity === "high"
        ? "border-rose-500/50 bg-rose-500/10 text-rose-700 dark:text-rose-300"
        : highestSeverity === "medium"
          ? "border-amber-500/40 bg-amber-500/10 text-amber-700 dark:text-amber-300"
          : "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300";

  return (
    <>
      <div
        className="fixed top-3 right-3 z-50 flex flex-col items-end gap-2"
        data-testid="cheat-violation-panel"
      >
        {/* Collapsed pill — always visible. */}
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className={cn(
            "inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium shadow-sm",
            "transition-all hover:shadow-md focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2",
            pillTone,
          )}
          aria-expanded={expanded}
          aria-controls="cheat-violation-panel-body"
          aria-label={`Proctoring: ${count} event${count === 1 ? "" : "s"}`}
          data-testid="cheat-violation-toggle"
        >
          <span className="relative flex h-2 w-2">
            <span
              className={cn(
                "absolute inset-0 rounded-full opacity-75 animate-ping",
                count === 0 ? "bg-emerald-500" : highestSeverity === "high" ? "bg-rose-500" : "bg-amber-500",
              )}
            />
            <span
              className={cn(
                "relative h-2 w-2 rounded-full",
                count === 0 ? "bg-emerald-500" : highestSeverity === "high" ? "bg-rose-500" : "bg-amber-500",
              )}
            />
          </span>
          <span className="font-mono tabular-nums">Live</span>
          <span className="opacity-60">·</span>
          <span data-testid="cheat-event-count">
            {count} event{count === 1 ? "" : "s"}
          </span>
          {expanded ? (
            <ChevronUp className="h-3 w-3 opacity-60" />
          ) : (
            <ChevronDown className="h-3 w-3 opacity-60" />
          )}
        </button>

        {/* Expanded panel. */}
        {expanded && (
          <div
            id="cheat-violation-panel-body"
            role="region"
            aria-label="Live proctoring events"
            className={cn(
              "w-80 max-h-[60vh] flex flex-col rounded-xl border bg-card shadow-md",
              "ring-1",
              SEVERITY_RING[highestSeverity],
            )}
          >
            {/* Header */}
            <div className="flex items-center justify-between border-b border-border/60 px-3 py-2.5">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-primary" />
                <div className="text-xs font-semibold leading-none">Proctoring log</div>
              </div>
              <Badge
                variant={highestSeverity === "high" ? "destructive" : highestSeverity === "medium" ? "warning" : "success"}
                className="text-[10px] uppercase tracking-wide"
              >
                {highestSeverity}
              </Badge>
            </div>

            {/* Filters */}
            <div className="flex flex-wrap gap-1 border-b border-border/60 px-3 py-2">
              {FILTERS.map((f) => (
                <button
                  key={f.key}
                  type="button"
                  onClick={() => setFilter(f.key)}
                  className={cn(
                    "rounded-full border px-2 py-0.5 text-[10px] font-medium transition-colors",
                    filter === f.key
                      ? "border-primary bg-primary/10 text-primary"
                      : "border-border bg-transparent text-muted-foreground hover:bg-muted/40",
                  )}
                >
                  {f.label}
                </button>
              ))}
            </div>

            {/* Event list */}
            <div className="flex-1 overflow-y-auto px-1 py-1">
              {filtered.length === 0 ? (
                <div className="grid place-items-center py-6 text-center text-[11px] text-muted-foreground">
                  <div className="flex flex-col items-center gap-1">
                    <Sparkles className="h-4 w-4 text-muted-foreground/60" />
                    {events.length === 0
                      ? "All clear — keep going."
                      : "No events match this filter."}
                  </div>
                </div>
              ) : (
                <ul className="space-y-0.5" data-testid="cheat-event-list">
                  {filtered.map((event, i) => {
                    const sev = severityOf(event.type);
                    return (
                      <li
                        key={`${event.timestamp}-${i}`}
                        className="flex items-start gap-2 rounded-md px-2 py-1.5 hover:bg-muted/40"
                      >
                        <span
                          className={cn(
                            "mt-1 h-2 w-2 shrink-0 rounded-full",
                            SEVERITY_DOT[sev],
                          )}
                          aria-label={`${sev} severity`}
                        />
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-medium truncate">
                              {labelOf(event.type)}
                            </span>
                            <span className="text-[10px] text-muted-foreground tabular-nums shrink-0">
                              {fmtTime(event.timestamp)}
                            </span>
                          </div>
                          <div className="text-[11px] text-muted-foreground truncate">
                            {describe(event)}
                          </div>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>

            {/* Footer */}
            <div className="border-t border-border/60 px-3 py-2 flex items-center justify-between">
              <button
                type="button"
                onClick={() => setPolicyOpen(true)}
                className="inline-flex items-center gap-1 text-[11px] text-muted-foreground hover:text-foreground transition-colors"
              >
                <HelpCircle className="h-3 w-3" />
                What does HireJays monitor?
              </button>
              {onSimulate && (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={onSimulate}
                  className="h-6 px-2 text-[10px] gap-1"
                  data-testid="cheat-simulate-button"
                >
                  <ShieldAlert className="h-3 w-3" />
                  Simulate
                </Button>
              )}
            </div>
          </div>
        )}
      </div>

      <Dialog open={policyOpen} onOpenChange={setPolicyOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-primary" />
              What HireJays monitors during this round
            </DialogTitle>
            <DialogDescription>
              Plain-language summary of every signal we collect and how
              it is used.
            </DialogDescription>
          </DialogHeader>
          <ul className="space-y-3 text-sm">
            <PolicyRow
              icon={Eye}
              title="Tab visibility"
              body="We log when this tab loses focus. Brief glances at another window are noted but rarely flagged."
            />
            <PolicyRow
              icon={ClipboardCopy}
              title="Copy / paste"
              body="Pasted answers are flagged. The first 200 characters of pasted text are stored so reviewers can verify."
            />
            <PolicyRow
              icon={MonitorPlay}
              title="Webcam frames"
              body="One photo every 30 seconds, only used to check you're at the screen. Frames are deleted within 30 days and never train AI models."
            />
            <PolicyRow
              icon={ShieldAlert}
              title="Behaviour signals"
              body="Burst typing, fullscreen exits, right-clicks and devtools open are recorded. None of these are auto-rejection — they go to a human reviewer."
            />
          </ul>
          <p className="rounded-md bg-muted/60 p-3 text-xs text-muted-foreground">
            You can withdraw consent at any time by closing this tab — partial
            results will not be scored. For full policy details, see your
            invitation email.
          </p>
        </DialogContent>
      </Dialog>
    </>
  );
}

function PolicyRow({
  icon: Icon,
  title,
  body,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  body: string;
}) {
  return (
    <li className="flex gap-3">
      <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-md bg-primary/10 text-primary">
        <Icon className="h-3.5 w-3.5" />
      </span>
      <div>
        <div className="text-xs font-semibold">{title}</div>
        <div className="text-xs text-muted-foreground leading-relaxed">{body}</div>
      </div>
    </li>
  );
}

export default CheatViolationPanel;
