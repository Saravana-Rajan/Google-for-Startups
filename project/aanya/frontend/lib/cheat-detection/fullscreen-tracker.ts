/**
 * Wraps the Fullscreen API for the duration of a test round.
 *
 * On `start()` (when `requestOnStart` is true) we ask the browser to
 * enter fullscreen — this must be triggered from a user gesture so the
 * caller is responsible for invoking `start()` from a click handler.
 * Every subsequent `fullscreenchange` that drops us out of fullscreen
 * emits a `fullscreen_exit` event for the backend.
 */

import type { SubTracker, TrackerContext } from "./types";

export interface FullscreenOptions {
  /** Request fullscreen as soon as `start()` runs. Default true. */
  requestOnStart?: boolean;
  /** Element to fullscreen. Defaults to `document.documentElement`. */
  target?: HTMLElement;
}

export class FullscreenTracker implements SubTracker {
  private readonly ctx: TrackerContext;
  private readonly requestOnStart: boolean;
  private target: HTMLElement | null;

  constructor(ctx: TrackerContext, opts: FullscreenOptions = {}) {
    this.ctx = ctx;
    this.requestOnStart = opts.requestOnStart ?? true;
    this.target = opts.target ?? null;
  }

  async start(): Promise<void> {
    if (typeof document === "undefined") return;
    document.addEventListener("fullscreenchange", this.onFullscreenChange);
    if (this.requestOnStart) {
      await this.requestFullscreen();
    }
  }

  stop(): void {
    if (typeof document === "undefined") return;
    document.removeEventListener("fullscreenchange", this.onFullscreenChange);
  }

  /** Request fullscreen on the configured target. Safe to call again. */
  async requestFullscreen(): Promise<void> {
    if (typeof document === "undefined") return;
    if (document.fullscreenElement) return;
    const target = this.target ?? document.documentElement;
    try {
      await target.requestFullscreen();
    } catch (err) {
      // The browser denied the request (no user gesture, iframe sandbox,
      // etc.). Surface as a low-severity exit event so HITL knows we
      // never had fullscreen in the first place.
      this.ctx.onEvent({
        type: "fullscreen_exit",
        timestamp: Date.now(),
        details: {
          reason: "request_failed",
          error: err instanceof Error ? err.message : String(err),
        },
      });
    }
  }

  private onFullscreenChange = (): void => {
    if (document.fullscreenElement === null) {
      this.ctx.onEvent({
        type: "fullscreen_exit",
        timestamp: Date.now(),
        details: { reason: "user_exited" },
      });
    }
  };
}
