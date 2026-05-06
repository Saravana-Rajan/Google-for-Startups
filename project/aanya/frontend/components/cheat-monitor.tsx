"use client";

/**
 * `<CheatMonitor>` wraps any test surface (MCQ, coding, tech-interview)
 * with the full browser-side cheat-detection pipeline.
 *
 *   1. **Consent dialog** (always shown on first mount unless the
 *      candidate has already accepted in this session). Blocks the test
 *      until they accept — clicking accept is also the user gesture
 *      `getUserMedia` needs to be allowed.
 *   2. **Live webcam preview** in a small floating card bottom-right.
 *      The candidate can always see what the camera sees (privacy by
 *      visibility) and the card is draggable.
 *   3. **Trackers**: visibility, copy/paste, fullscreen exit, devtools,
 *      typing rhythm, webcam snapshots — all from `lib/cheat-detection`.
 *      Events flow into a React state buffer that drives the live panel.
 *   4. **Violation panel** (top-right) — a separate `<CheatViolationPanel>`
 *      that reads from `useCheatMonitor()`. Collapsed by default into a
 *      "Live · N events" pill, expands to show the full event log.
 *   5. **Toast escalation** — when severity crosses the high threshold
 *      (e.g. 5+ tab switches, paste, multiple faces) we surface a single
 *      friendly nudge to the candidate without blocking the test.
 *
 * The component intentionally runs in **offline mode** by default — no
 * network call is made for events or webcam frames. The backend wiring
 * is out of scope for this revamp; the goal is to make every signal
 * visible end-to-end so a demo lands.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { Camera, ShieldCheck, VideoOff } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { CheatTracker, type CheatEvent, type CheatEventType } from "@/lib/cheat-detection";
import { CheatViolationPanel, severityOf, labelOf } from "@/components/cheat-violation-panel";
import { cn } from "@/lib/utils";

export interface CheatMonitorProps {
  roundId: string;
  candidateId: string;
  /** Backend origin. Defaults to `NEXT_PUBLIC_API_BASE_URL` then "". */
  apiBaseUrl?: string;
  /**
   * Skip the consent dialog and start trackers immediately. Use only for
   * automated tests — the demo / production flow should always show the
   * consent step so the user gesture exists for `getUserMedia`.
   */
  skipConsent?: boolean;
  /**
   * If true, fire a mock event every ~45 s so the live panel feels alive
   * during a demo. Defaults to true when no real `roundId` was supplied
   * (i.e. the page is running in mock mode).
   */
  autoSimulate?: boolean;
  /** Display the violation panel + webcam PiP. Default true. */
  showOverlay?: boolean;
  children: React.ReactNode;
}

export const CHEAT_MONITOR_CONSENT_COPY = {
  title: "Proctoring is on for this round",
  body:
    "To keep this assessment fair for every candidate, HireJays monitors a few signals while you take the test:",
  bullets: [
    "Live webcam (face check every 30 seconds — you can see the preview the whole time)",
    "Tab switches, copy/paste, and exiting fullscreen",
    "Typing rhythm to detect pasted answers",
  ],
  privacy:
    "Recordings are stored only for review of this attempt and deleted within 30 days. They are never used to train AI models or shared with third parties. You can decline and reschedule.",
  accept: "I consent — start the test",
  decline: "Decline and exit",
};

// -- Public hook ------------------------------------------------------------

export interface CheatMonitorContextValue {
  /** Total event count — used for the "Violations: N" badge in headers. */
  count: number;
  /** Live event buffer in chronological order. */
  events: CheatEvent[];
  /** Inject a mock event (used by the demo "Simulate violation" button). */
  simulate: (type?: CheatEventType) => void;
  /** True once the candidate has accepted the consent dialog. */
  active: boolean;
}

const CheatMonitorContext = createContext<CheatMonitorContextValue | null>(null);

export function useCheatMonitor(): CheatMonitorContextValue {
  const ctx = useContext(CheatMonitorContext);
  if (!ctx) {
    // Returning a zero-state instead of throwing means a page can render
    // its violation counter even when it isn't currently wrapped (e.g.
    // server-rendered SSR pass before hydration). This is friendlier
    // than an unrecoverable error.
    return { count: 0, events: [], simulate: () => undefined, active: false };
  }
  return ctx;
}

// -- Demo simulation --------------------------------------------------------

const MOCK_EVENT_ROTATION: CheatEventType[] = [
  "tab_switch",
  "copy_detected",
  "fullscreen_exit",
  "multiple_faces",
  "paste_detected",
  "right_click",
];

/** How long between auto-simulated events when `autoSimulate` is true. */
const AUTO_SIMULATE_INTERVAL_MS = 45_000;
/** How many tab switches before we treat the cumulative pattern as high. */
const TAB_SWITCH_ESCALATION_THRESHOLD = 5;

function buildMockEvent(type: CheatEventType): CheatEvent {
  const now = Date.now();
  switch (type) {
    case "tab_switch":
      return { type, timestamp: now, details: { hidden_ms: 4200, simulated: true } };
    case "copy_detected":
      return { type, timestamp: now, details: { simulated: true } };
    case "fullscreen_exit":
      return { type, timestamp: now, details: { reason: "user_exited", simulated: true } };
    case "multiple_faces":
      return { type, timestamp: now, details: { face_count: 2, confidence: 0.86, simulated: true } };
    case "paste_detected":
      return { type, timestamp: now, details: { length: 142, simulated: true } };
    case "right_click":
      return { type, timestamp: now, details: { x: 200, y: 220, simulated: true } };
    default:
      return { type, timestamp: now, details: { simulated: true } };
  }
}

// -- Component --------------------------------------------------------------

export function CheatMonitor({
  roundId,
  candidateId,
  apiBaseUrl,
  skipConsent = false,
  autoSimulate,
  showOverlay = true,
  children,
}: CheatMonitorProps) {
  const apiBase = apiBaseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "";
  // The demo runs entirely offline (no backend). Once the API endpoints are
  // wired we can flip `offline` based on a config flag.
  const offline = true;

  const [consentOpen, setConsentOpen] = useState(!skipConsent);
  const [running, setRunning] = useState(skipConsent);
  const [webcamFailed, setWebcamFailed] = useState(false);
  const [events, setEvents] = useState<CheatEvent[]>([]);
  const trackerRef = useRef<CheatTracker | null>(null);
  const previewMountRef = useRef<HTMLDivElement | null>(null);
  const escalatedRef = useRef(false);
  const tabSwitchCountRef = useRef(0);

  // Demo auto-simulate defaults to ON for "demo" round IDs so a judge
  // watching the page sees the panel come alive even without interaction.
  const shouldAutoSimulate = autoSimulate ?? (roundId === "demo" || roundId.startsWith("tech-interview-demo"));

  const onTrackerEvent = useCallback((event: CheatEvent) => {
    setEvents((prev) => [...prev, event]);

    // Severity escalation — friendly nudge to the candidate.
    const sev = severityOf(event.type);
    if (event.type === "tab_switch") {
      tabSwitchCountRef.current += 1;
    }
    const tabEscalated =
      event.type === "tab_switch" &&
      tabSwitchCountRef.current >= TAB_SWITCH_ESCALATION_THRESHOLD;

    if (
      (sev === "high" && !escalatedRef.current) ||
      tabEscalated
    ) {
      // Only fire the toast once per session per escalation type so we
      // don't spam the candidate; reset on a fresh round (component
      // remount).
      if (!escalatedRef.current) {
        escalatedRef.current = true;
        toast.warning(
          `Please keep your eyes on the test — we noticed ${labelOf(event.type).toLowerCase()}. Recruiters will review.`,
          { duration: 6000, id: "cheat-escalation" },
        );
      }
    }
  }, []);

  // Tear down on unmount no matter what.
  useEffect(() => {
    return () => {
      trackerRef.current?.stop();
      trackerRef.current = null;
    };
  }, []);

  // Auto-simulate timer.
  useEffect(() => {
    if (!shouldAutoSimulate || !running) return;
    let i = 0;
    const t = setInterval(() => {
      const type = MOCK_EVENT_ROTATION[i % MOCK_EVENT_ROTATION.length];
      i += 1;
      const evt = buildMockEvent(type);
      // Push through the tracker so the recorded event also flows to the
      // backend buffer (in case offline mode is ever flipped off).
      trackerRef.current?.injectEvent(evt);
      // The tracker callback will update React state for us. If for some
      // reason the tracker isn't running yet, fall back to a direct push.
      if (!trackerRef.current) {
        onTrackerEvent(evt);
      }
    }, AUTO_SIMULATE_INTERVAL_MS);
    return () => clearInterval(t);
  }, [running, shouldAutoSimulate, onTrackerEvent]);

  const beginTracking = async () => {
    setConsentOpen(false);
    const tracker = new CheatTracker({
      roundId,
      candidateId,
      apiBaseUrl: apiBase,
      offline,
      webcamMount: previewMountRef.current,
      onEvent: onTrackerEvent,
      // The fullscreen prompt is annoying inside a normal browser tab and
      // gets blocked anyway — only listen for exits.
      fullscreen: { requestOnStart: false },
    });
    trackerRef.current = tracker;
    try {
      await tracker.start();
      setRunning(true);
      // If the webcam permission was denied, the snapshotter emits a
      // `face_not_visible` event with `reason: "permission_denied"`. We
      // detect that here so the camera badge can flip to "unavailable".
      const denied = tracker
        .getEvents()
        .some(
          (e) =>
            e.type === "face_not_visible" &&
            (e.details as Record<string, unknown> | undefined)?.reason === "permission_denied",
        );
      if (denied) setWebcamFailed(true);
    } catch {
      setWebcamFailed(true);
      setRunning(true);
    }
  };

  const declineConsent = () => {
    setConsentOpen(false);
    if (typeof window !== "undefined") {
      window.location.href = "/portal";
    }
  };

  const simulate = useCallback(
    (type?: CheatEventType) => {
      const next =
        type ??
        MOCK_EVENT_ROTATION[
          Math.floor(Math.random() * MOCK_EVENT_ROTATION.length)
        ];
      const evt = buildMockEvent(next);
      trackerRef.current?.injectEvent(evt);
      // Ensure UI updates even if the tracker isn't running yet.
      if (!trackerRef.current) {
        onTrackerEvent(evt);
      }
    },
    [onTrackerEvent],
  );

  // Expose the simulate fn to the global scope in dev so playwright /
  // browser_evaluate can call it without picking through React internals.
  useEffect(() => {
    if (typeof window === "undefined") return;
    (window as unknown as { __cheatMonitor?: { simulate: typeof simulate; events: () => CheatEvent[] } }).__cheatMonitor = {
      simulate,
      events: () => events,
    };
    return () => {
      delete (window as unknown as { __cheatMonitor?: unknown }).__cheatMonitor;
    };
  }, [simulate, events]);

  const ctxValue = useMemo<CheatMonitorContextValue>(
    () => ({ count: events.length, events, simulate, active: running }),
    [events, simulate, running],
  );

  return (
    <CheatMonitorContext.Provider value={ctxValue}>
      <div className="relative">
        {/* Live violation panel — top-right floating overlay.        */}
        {showOverlay && (
          <CheatViolationPanel
            events={events}
            onSimulate={() => simulate()}
            hidden={!running}
          />
        )}

        {/* Live webcam preview card — bottom-right. The mount div is always
         *  rendered (so its ref is bound before `beginTracking` reads it),
         *  but the wrapper card only becomes visible once tracking starts
         *  AND the webcam was acquired successfully. */}
        {showOverlay && (
          <div
            className={cn(
              "fixed bottom-3 right-3 z-40 w-44 rounded-xl border bg-card p-2 shadow-md",
              (!running || webcamFailed) && "hidden",
            )}
            data-testid="cheat-webcam-preview"
          >
            <div
              ref={previewMountRef}
              className="relative w-full aspect-[4/3] overflow-hidden rounded-md bg-muted"
            />
            <div className="mt-1.5 flex items-center justify-between gap-1 text-[10px] text-muted-foreground">
              <span className="flex items-center gap-1">
                <span className="h-1.5 w-1.5 rounded-full bg-rose-500 animate-pulse" />
                Recording for proctoring
              </span>
              <Camera className="h-3 w-3" />
            </div>
          </div>
        )}

        {/* Webcam-unavailable badge — only when running but the camera failed. */}
        {showOverlay && running && webcamFailed && (
          <div
            className="fixed bottom-3 right-3 z-40 inline-flex items-center gap-1.5 rounded-full border border-amber-400/50 bg-amber-500/10 px-3 py-1.5 text-[11px] font-medium text-amber-700 dark:text-amber-300 shadow-sm"
            role="status"
          >
            <VideoOff className="h-3 w-3" />
            Webcam unavailable
          </div>
        )}

        {/* Consent dialog — blocks until accepted or declined. We
         *  intentionally do NOT wire `onOpenChange` to `declineConsent`
         *  because Radix would invoke it when we programmatically close
         *  the dialog after the user accepts; the only paths that close
         *  the dialog are the two action buttons below. */}
        <Dialog open={consentOpen}>
          <DialogContent
            className="sm:max-w-md"
            onPointerDownOutside={(e) => e.preventDefault()}
            onEscapeKeyDown={(e) => e.preventDefault()}
            onInteractOutside={(e) => e.preventDefault()}
            data-testid="cheat-consent-dialog"
          >
            <DialogHeader>
              <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-full bg-primary/10">
                <ShieldCheck className="h-5 w-5 text-primary" />
              </div>
              <DialogTitle className="text-center">
                {CHEAT_MONITOR_CONSENT_COPY.title}
              </DialogTitle>
              <DialogDescription className="text-center">
                {CHEAT_MONITOR_CONSENT_COPY.body}
              </DialogDescription>
            </DialogHeader>

            <ul className="space-y-2 text-sm">
              {CHEAT_MONITOR_CONSENT_COPY.bullets.map((line) => (
                <li key={line} className="flex gap-2">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-primary" />
                  <span className="text-muted-foreground">{line}</span>
                </li>
              ))}
            </ul>

            <p className="rounded-md bg-muted/60 p-3 text-xs text-muted-foreground">
              {CHEAT_MONITOR_CONSENT_COPY.privacy}
            </p>

            <DialogFooter className="gap-2 sm:gap-2">
              <Button
                variant="outline"
                onClick={declineConsent}
                data-testid="cheat-consent-decline"
              >
                {CHEAT_MONITOR_CONSENT_COPY.decline}
              </Button>
              <Button
                onClick={() => void beginTracking()}
                data-testid="cheat-consent-accept"
              >
                {CHEAT_MONITOR_CONSENT_COPY.accept}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {children}
      </div>
    </CheatMonitorContext.Provider>
  );
}

// -- Header counter helper --------------------------------------------------

/**
 * Compact "Violations: N" pill, designed to live in the test page header.
 * Reads from the surrounding `<CheatMonitor>`. Gracefully no-ops when
 * rendered outside the provider so consumers don't need to be defensive.
 */
export function CheatMonitorHeaderBadge({
  className,
}: {
  className?: string;
}) {
  const { count, active } = useCheatMonitor();
  if (!active && count === 0) {
    return (
      <span
        className={cn(
          "inline-flex items-center gap-1.5 rounded-md border border-border/60 bg-muted/40 px-2 py-1 text-[11px] font-medium text-muted-foreground",
          className,
        )}
      >
        <ShieldCheck className="h-3 w-3" />
        Proctoring · awaiting consent
      </span>
    );
  }
  const tone =
    count === 0
      ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
      : count >= 5
        ? "border-rose-500/50 bg-rose-500/10 text-rose-700 dark:text-rose-300"
        : "border-amber-500/40 bg-amber-500/10 text-amber-700 dark:text-amber-300";
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-medium tabular-nums",
        tone,
        className,
      )}
      data-testid="cheat-header-counter"
    >
      <ShieldCheck className="h-3 w-3" />
      Violations: {count}
    </span>
  );
}

export default CheatMonitor;
