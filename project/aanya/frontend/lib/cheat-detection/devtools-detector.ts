/**
 * Best-effort DevTools open detector.
 *
 * Two heuristics run on a 1 s loop:
 *   1. **Window-size diff** — when DevTools is docked, the gap between
 *      `outerHeight - innerHeight` (or width) jumps past a threshold.
 *   2. **`console.log` toString trick** — DevTools eagerly stringifies
 *      values it pretty-prints. Logging an object with a custom
 *      `toString()` lets us know the panel is open. This is a
 *      well-known but not foolproof trick, hence the additional
 *      window-size check.
 *
 * No mechanism is bulletproof — a determined cheat can always undock
 * DevTools to a separate window. Treat the signal as suggestive, not
 * definitive.
 */

import type { SubTracker, TrackerContext } from "./types";

const POLL_MS = 1000;
const SIZE_DIFF_THRESHOLD = 160;

export class DevtoolsDetector implements SubTracker {
  private readonly ctx: TrackerContext;
  private timer: ReturnType<typeof setInterval> | null = null;
  private fired = false;

  constructor(ctx: TrackerContext) {
    this.ctx = ctx;
  }

  start(): void {
    if (typeof window === "undefined") return;
    this.timer = setInterval(this.poll, POLL_MS);
  }

  stop(): void {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = null;
    }
  }

  private poll = (): void => {
    if (this.fired) return;
    if (this.checkBySize() || this.checkByToString()) {
      this.fired = true;
      this.ctx.onEvent({
        type: "dev_tools_open",
        timestamp: Date.now(),
        details: {},
      });
    }
  };

  private checkBySize(): boolean {
    const widthDiff = window.outerWidth - window.innerWidth;
    const heightDiff = window.outerHeight - window.innerHeight;
    return widthDiff > SIZE_DIFF_THRESHOLD || heightDiff > SIZE_DIFF_THRESHOLD;
  }

  private checkByToString(): boolean {
    let invoked = false;
    const probe: { toString(): string } = {
      toString() {
        invoked = true;
        return "";
      },
    };
    // Fire-and-forget log; DevTools will call toString() when it
    // formats the object for the console.
    // eslint-disable-next-line no-console
    console.debug(probe);
    return invoked;
  }
}
