/**
 * Public entry-point for the browser-side cheat-detection pipeline.
 *
 * `CheatTracker` composes every sub-tracker, owns the in-memory event
 * buffer and ships it to the backend in 5-second batches via
 * `POST /api/cheat/events`. Webcam frames are uploaded out-of-band by
 * the `WebcamSnapshotter` itself.
 */

import { CopyPasteDetector, type CopyPasteOptions } from "./copy-paste-detector";
import { DevtoolsDetector } from "./devtools-detector";
import { FullscreenTracker, type FullscreenOptions } from "./fullscreen-tracker";
import { TypingPatternTracker, type TypingTrackerOptions } from "./typing-pattern-tracker";
import type { CheatEvent, SubTracker, TrackerContext } from "./types";
import { VisibilityTracker } from "./visibility-tracker";
import { WebcamSnapshotter } from "./webcam-snapshotter";

export type { CheatEvent, CheatEventType, SubTracker, TrackerContext } from "./types";
export { VisibilityTracker } from "./visibility-tracker";
export { CopyPasteDetector } from "./copy-paste-detector";
export { TypingPatternTracker } from "./typing-pattern-tracker";
export { FullscreenTracker } from "./fullscreen-tracker";
export { DevtoolsDetector } from "./devtools-detector";
export { WebcamSnapshotter } from "./webcam-snapshotter";

export interface CheatTrackerOptions {
  roundId: string;
  candidateId: string;
  /** Origin of the backend FastAPI service, e.g. "https://api.aanya.ai". */
  apiBaseUrl: string;
  /** Optional bearer token forwarded to backend requests. */
  authToken?: string;
  /** DOM element that hosts the live webcam preview `<video>`. */
  webcamMount?: HTMLElement | null;
  /** How often to flush the in-memory event buffer. Default 5 000 ms. */
  flushIntervalMs?: number;
  copyPaste?: CopyPasteOptions;
  fullscreen?: FullscreenOptions;
  typing?: TypingTrackerOptions;
  /** Skip the webcam tracker entirely (e.g. when consent was denied). */
  disableWebcam?: boolean;
  /**
   * If true, skip the periodic POST to `/api/cheat/events` and the webcam
   * frame upload. The in-memory event stream + on-screen indicators all
   * still work — we just don't reach for a backend that isn't wired yet.
   */
  offline?: boolean;
  /**
   * Fires immediately for every event observed (in addition to being
   * appended to the internal buffer). Lets the React wrapper update its
   * own counter / panel state in real time.
   */
  onEvent?: (event: CheatEvent) => void;
}

const DEFAULT_FLUSH_MS = 5_000;

export class CheatTracker {
  private readonly opts: CheatTrackerOptions;
  private readonly events: CheatEvent[] = [];
  private readonly subs: SubTracker[] = [];
  private flushTimer: ReturnType<typeof setInterval> | null = null;
  private contextMenuHandler: ((e: MouseEvent) => void) | null = null;
  private started = false;

  constructor(opts: CheatTrackerOptions) {
    this.opts = opts;
  }

  async start(): Promise<void> {
    if (this.started) return;
    this.started = true;

    const ctx: TrackerContext = {
      roundId: this.opts.roundId,
      candidateId: this.opts.candidateId,
      onEvent: (event) => this.recordEvent(event),
    };

    this.subs.push(new VisibilityTracker(ctx));
    this.subs.push(new CopyPasteDetector(ctx, this.opts.copyPaste));
    this.subs.push(new TypingPatternTracker(ctx, this.opts.typing));
    // Don't auto-request fullscreen by default — the demo runs inside an
    // iframe / regular tab and Chrome will deny the request anyway. The
    // tracker still fires `fullscreen_exit` if the candidate manually
    // toggles fullscreen on and then off.
    const fullscreenOpts: FullscreenOptions = {
      requestOnStart: false,
      ...(this.opts.fullscreen ?? {}),
    };
    this.subs.push(new FullscreenTracker(ctx, fullscreenOpts));
    this.subs.push(new DevtoolsDetector(ctx));
    if (!this.opts.disableWebcam) {
      this.subs.push(
        new WebcamSnapshotter(ctx, {
          attachTo: this.opts.webcamMount ?? null,
          endpoint: `${this.opts.apiBaseUrl.replace(/\/$/, "")}/api/cheat/analyze-frame`,
          authToken: this.opts.authToken,
          offline: this.opts.offline ?? false,
        }),
      );
    }

    // Right-click is handled inline rather than as its own class — it
    // is one listener and shares the right-click context entirely.
    this.contextMenuHandler = (event: MouseEvent) => {
      ctx.onEvent({
        type: "right_click",
        timestamp: Date.now(),
        details: { x: event.clientX, y: event.clientY },
      });
    };
    document.addEventListener("contextmenu", this.contextMenuHandler, true);

    for (const sub of this.subs) {
      await Promise.resolve(sub.start());
    }

    this.flushTimer = setInterval(
      () => void this.flush(),
      this.opts.flushIntervalMs ?? DEFAULT_FLUSH_MS,
    );
  }

  stop(): void {
    if (!this.started) return;
    this.started = false;
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
      this.flushTimer = null;
    }
    if (this.contextMenuHandler) {
      document.removeEventListener("contextmenu", this.contextMenuHandler, true);
      this.contextMenuHandler = null;
    }
    for (const sub of this.subs) {
      try {
        sub.stop();
      } catch {
        // Sub-tracker teardown should never throw, but if it does we
        // want every other tracker to still get a chance to stop.
      }
    }
    this.subs.length = 0;
    // One final flush so we never lose a tail of events on unmount.
    void this.flush();
  }

  /** Snapshot of all events observed so far (read-only copy). */
  getEvents(): CheatEvent[] {
    return [...this.events];
  }

  /**
   * Programmatically inject a cheat event. Used by the React wrapper's
   * "Simulate violation" button and by the demo auto-fire mode so the
   * UI can be exercised end-to-end without the candidate actually
   * tab-switching or pasting.
   */
  injectEvent(event: CheatEvent): void {
    this.recordEvent(event);
  }

  private recordEvent(event: CheatEvent): void {
    this.events.push(event);
    try {
      this.opts.onEvent?.(event);
    } catch {
      // The wrapper's listener should never throw, but if it does we still
      // want the buffered event to be flushed normally.
    }
  }

  private async flush(): Promise<void> {
    if (this.events.length === 0) return;
    if (this.opts.offline) {
      // Demo / no-backend mode: drain the buffer without POSTing so it
      // does not grow without bound, but keep a console breadcrumb so a
      // dev tools observer can still see the flush cadence.
      const drained = this.events.splice(0, this.events.length);
      // eslint-disable-next-line no-console
      console.debug(
        "[cheat-detection] offline flush",
        { count: drained.length, types: drained.map((e) => e.type) },
      );
      return;
    }
    const batch = this.events.splice(0, this.events.length);
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (this.opts.authToken) {
        headers["Authorization"] = `Bearer ${this.opts.authToken}`;
      }
      await fetch(`${this.opts.apiBaseUrl.replace(/\/$/, "")}/api/cheat/events`, {
        method: "POST",
        headers,
        keepalive: true,
        body: JSON.stringify({
          round_id: this.opts.roundId,
          candidate_id: this.opts.candidateId,
          events: batch,
        }),
      });
    } catch {
      // Re-queue on failure so we try again on the next flush. Order
      // is preserved at the front so the backend still sees events
      // chronologically.
      this.events.unshift(...batch);
    }
  }
}
