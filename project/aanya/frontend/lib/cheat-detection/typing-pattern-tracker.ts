/**
 * Detects "paste-as-typing" by watching keystroke intervals on test
 * inputs.
 *
 * Real human typing follows a roughly log-normal distribution with a
 * median around 120-200 ms between keys. When a script types the same
 * payload it tends to fire >50 keys in <500 ms, which lights up our
 * `unusual_typing_burst` flag. We also keep a rolling median + variance
 * for HITL reviewers who want to inspect the raw distribution later.
 */

import type { SubTracker, TrackerContext } from "./types";

export interface TypingTrackerOptions {
  /** Number of keystrokes that constitute a burst. Default 50. */
  burstChars?: number;
  /** Time window for the burst, in ms. Default 500. */
  burstWindowMs?: number;
  /** Maximum number of intervals retained for the rolling stats. */
  rollingWindow?: number;
}

const DEFAULT_BURST_CHARS = 50;
const DEFAULT_BURST_WINDOW_MS = 500;
const DEFAULT_ROLLING_WINDOW = 200;

export class TypingPatternTracker implements SubTracker {
  private readonly ctx: TrackerContext;
  private readonly burstChars: number;
  private readonly burstWindowMs: number;
  private readonly rollingWindow: number;

  /** Last keystroke timestamps inside the active burst window. */
  private burstTimestamps: number[] = [];
  /** Inter-keystroke intervals for the rolling stats window. */
  private intervals: number[] = [];
  private lastKeyAt: number | null = null;
  private burstReported = false;

  constructor(ctx: TrackerContext, opts: TypingTrackerOptions = {}) {
    this.ctx = ctx;
    this.burstChars = opts.burstChars ?? DEFAULT_BURST_CHARS;
    this.burstWindowMs = opts.burstWindowMs ?? DEFAULT_BURST_WINDOW_MS;
    this.rollingWindow = opts.rollingWindow ?? DEFAULT_ROLLING_WINDOW;
  }

  start(): void {
    if (typeof document === "undefined") return;
    document.addEventListener("keydown", this.onKeyDown, true);
  }

  stop(): void {
    if (typeof document === "undefined") return;
    document.removeEventListener("keydown", this.onKeyDown, true);
  }

  /** Public: snapshot the current rolling stats. Useful for tests. */
  getStats(): { medianMs: number | null; varianceMs: number | null; samples: number } {
    if (this.intervals.length === 0) {
      return { medianMs: null, varianceMs: null, samples: 0 };
    }
    const sorted = [...this.intervals].sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    const median =
      sorted.length % 2 === 0 ? (sorted[mid - 1] + sorted[mid]) / 2 : sorted[mid];
    const mean = sorted.reduce((s, v) => s + v, 0) / sorted.length;
    const variance =
      sorted.reduce((s, v) => s + (v - mean) ** 2, 0) / sorted.length;
    return { medianMs: median, varianceMs: variance, samples: sorted.length };
  }

  private onKeyDown = (event: KeyboardEvent): void => {
    // Ignore modifier-only presses and non-character keys so Shift-Tab
    // navigation does not poison the stats.
    if (event.key.length !== 1 && event.key !== "Backspace") {
      return;
    }
    const now = Date.now();

    if (this.lastKeyAt !== null) {
      const dt = now - this.lastKeyAt;
      this.intervals.push(dt);
      if (this.intervals.length > this.rollingWindow) {
        this.intervals.shift();
      }
    }
    this.lastKeyAt = now;

    // Slide the burst window forward.
    this.burstTimestamps.push(now);
    const cutoff = now - this.burstWindowMs;
    while (this.burstTimestamps.length && this.burstTimestamps[0] < cutoff) {
      this.burstTimestamps.shift();
    }

    if (this.burstTimestamps.length >= this.burstChars) {
      if (!this.burstReported) {
        this.burstReported = true;
        const stats = this.getStats();
        this.ctx.onEvent({
          type: "unusual_typing_burst",
          timestamp: now,
          details: {
            chars: this.burstTimestamps.length,
            window_ms: this.burstWindowMs,
            median_ms: stats.medianMs,
            variance_ms: stats.varianceMs,
          },
        });
      }
    } else if (this.burstTimestamps.length < this.burstChars / 2) {
      // Re-arm only after typing has clearly slowed back down.
      this.burstReported = false;
    }
  };
}
