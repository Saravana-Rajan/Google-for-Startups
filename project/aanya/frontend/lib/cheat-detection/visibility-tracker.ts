/**
 * Tracks tab focus loss via the Page Visibility API and `window.blur`.
 *
 * Emits two distinct events so the backend can grade them differently:
 *   * `tab_switch`   — the document moved to the background (tab change,
 *     OS app switch, or screen lock).
 *   * `window_blur`  — the window lost keyboard focus without going to
 *     the background (e.g. clicking on a different desktop window).
 *
 * Each event carries a `hidden_ms` detail measured from when the tab
 * became hidden until it returned to view, so the aggregator can later
 * weight a 200 ms blur differently from a 30 s tab switch.
 */

import type { SubTracker, TrackerContext } from "./types";

export class VisibilityTracker implements SubTracker {
  private hiddenAt: number | null = null;
  private blurAt: number | null = null;
  private readonly ctx: TrackerContext;

  constructor(ctx: TrackerContext) {
    this.ctx = ctx;
  }

  start(): void {
    if (typeof document === "undefined") return;
    document.addEventListener("visibilitychange", this.onVisibilityChange);
    window.addEventListener("blur", this.onBlur);
    window.addEventListener("focus", this.onFocus);
  }

  stop(): void {
    if (typeof document === "undefined") return;
    document.removeEventListener("visibilitychange", this.onVisibilityChange);
    window.removeEventListener("blur", this.onBlur);
    window.removeEventListener("focus", this.onFocus);
  }

  private onVisibilityChange = (): void => {
    if (document.visibilityState === "hidden") {
      this.hiddenAt = Date.now();
      return;
    }
    // Document became visible — emit the tab_switch event with duration.
    if (this.hiddenAt !== null) {
      const hiddenMs = Date.now() - this.hiddenAt;
      this.hiddenAt = null;
      this.ctx.onEvent({
        type: "tab_switch",
        timestamp: Date.now(),
        details: { hidden_ms: hiddenMs },
      });
    }
  };

  private onBlur = (): void => {
    // Only treat as window_blur if the tab is still visible (otherwise
    // visibilitychange will own the event).
    if (document.visibilityState === "hidden") return;
    this.blurAt = Date.now();
  };

  private onFocus = (): void => {
    if (this.blurAt === null) return;
    const blurredMs = Date.now() - this.blurAt;
    this.blurAt = null;
    // Ignore micro-blurs (<150ms) caused by transient focus shifts so we
    // do not flood the backend.
    if (blurredMs < 150) return;
    this.ctx.onEvent({
      type: "window_blur",
      timestamp: Date.now(),
      details: { blurred_ms: blurredMs },
    });
  };
}
