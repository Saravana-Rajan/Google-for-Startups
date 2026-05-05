"use client";

/**
 * `<CheatMonitor>` wraps any test surface (MCQ, coding, etc.) with the
 * full browser-side cheat-detection pipeline.
 *
 *  * Renders a discreet "Monitored" indicator (camera icon) in the
 *    top-right of the wrapped page.
 *  * Renders a small floating live webcam preview so the candidate
 *    knows exactly what is being captured (privacy by visibility).
 *  * Shows a consent dialog before any tracker starts. The candidate
 *    must explicitly click "Accept and Begin" — declining cancels the
 *    round and ends the session.
 *
 * The component is intentionally non-blocking after consent: if the
 * webcam permission is denied at the OS level the test still proceeds,
 * but the backend will see `face_not_visible` flags and the HITL
 * reviewer will judge accordingly.
 */

import { useEffect, useRef, useState } from "react";
import { Camera, ShieldCheck, VideoOff } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { CheatTracker } from "@/lib/cheat-detection";
import { cn } from "@/lib/utils";

export interface CheatMonitorProps {
  roundId: string;
  candidateId: string;
  /** Backend origin. Defaults to `NEXT_PUBLIC_API_BASE_URL` then "". */
  apiBaseUrl?: string;
  /** Skip the consent dialog (e.g. during local development). */
  skipConsent?: boolean;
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

export function CheatMonitor({
  roundId,
  candidateId,
  apiBaseUrl,
  skipConsent = false,
  children,
}: CheatMonitorProps) {
  const apiBase =
    apiBaseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "";
  const [consentOpen, setConsentOpen] = useState(!skipConsent);
  const [running, setRunning] = useState(false);
  const [webcamFailed, setWebcamFailed] = useState(false);
  const trackerRef = useRef<CheatTracker | null>(null);
  const previewMountRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    return () => {
      // Stop the tracker on unmount no matter what state we ended in.
      trackerRef.current?.stop();
      trackerRef.current = null;
    };
  }, []);

  const beginTracking = async () => {
    setConsentOpen(false);
    const tracker = new CheatTracker({
      roundId,
      candidateId,
      apiBaseUrl: apiBase,
      webcamMount: previewMountRef.current,
    });
    trackerRef.current = tracker;
    try {
      await tracker.start();
      setRunning(true);
    } catch {
      // start() should never throw, but if a sub-tracker did we still
      // want to mark the indicator as "monitoring failed" so HITL can
      // tell from the report whether webcam coverage existed.
      setWebcamFailed(true);
      setRunning(true);
    }
  };

  const declineConsent = () => {
    setConsentOpen(false);
    if (typeof window !== "undefined") {
      // Send the candidate back to their portal home — the round will
      // be marked "not started" in the audit trail.
      window.location.href = "/portal";
    }
  };

  return (
    <div className="relative">
      {/* Monitored indicator — top-right, intentionally discreet. */}
      {running && (
        <div className="fixed top-3 right-3 z-40 flex items-center gap-2">
          <Badge
            variant={webcamFailed ? "warning" : "info"}
            className="gap-1.5 shadow-sm"
          >
            {webcamFailed ? (
              <VideoOff className="h-3 w-3" />
            ) : (
              <Camera className="h-3 w-3" />
            )}
            {webcamFailed ? "Webcam unavailable" : "Monitored"}
          </Badge>
        </div>
      )}

      {/* Live webcam preview card — bottom-right, small. The mount div
       *  is always rendered so its ref is bound before `beginTracking`
       *  reads it; the wrapper card is only visible once tracking is
       *  actually running and the webcam was acquired successfully. */}
      <div
        className={cn(
          "fixed bottom-3 right-3 z-40 w-44 rounded-lg border bg-card p-2 shadow-md",
          (!running || webcamFailed) && "hidden",
        )}
      >
        <div
          ref={previewMountRef}
          className="relative w-full aspect-[4/3] overflow-hidden rounded-md bg-muted"
        />
        <div className="mt-1.5 flex items-center gap-1 text-[10px] text-muted-foreground">
          <span className="h-1.5 w-1.5 rounded-full bg-rose-500 animate-pulse" />
          Recording for proctoring
        </div>
      </div>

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
            <Button variant="outline" onClick={declineConsent}>
              {CHEAT_MONITOR_CONSENT_COPY.decline}
            </Button>
            <Button onClick={() => void beginTracking()}>
              {CHEAT_MONITOR_CONSENT_COPY.accept}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {children}
    </div>
  );
}

export default CheatMonitor;
