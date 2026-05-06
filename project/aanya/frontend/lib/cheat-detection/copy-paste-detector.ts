/**
 * Copy/paste/cut clipboard listener for the active test surface.
 *
 * The detector binds at `document` level (capture phase) so it cannot
 * be bypassed by a stop-propagation handler on a child element. When
 * `prevent` is true, the underlying clipboard action is also cancelled
 * via `event.preventDefault()` — the candidate sees their attempt
 * silently fail.
 */

import type { SubTracker, TrackerContext } from "./types";

export interface CopyPasteOptions {
  /** Cancel the clipboard event after recording it. Defaults to false. */
  prevent?: boolean;
}

export class CopyPasteDetector implements SubTracker {
  private readonly ctx: TrackerContext;
  private readonly prevent: boolean;

  constructor(ctx: TrackerContext, opts: CopyPasteOptions = {}) {
    this.ctx = ctx;
    this.prevent = opts.prevent ?? false;
  }

  start(): void {
    if (typeof document === "undefined") return;
    document.addEventListener("copy", this.onCopy, true);
    document.addEventListener("paste", this.onPaste, true);
    document.addEventListener("cut", this.onCut, true);
  }

  stop(): void {
    if (typeof document === "undefined") return;
    document.removeEventListener("copy", this.onCopy, true);
    document.removeEventListener("paste", this.onPaste, true);
    document.removeEventListener("cut", this.onCut, true);
  }

  private onCopy = (event: ClipboardEvent): void => {
    this.emit("copy_detected", event);
  };

  private onPaste = (event: ClipboardEvent): void => {
    const sample = (event.clipboardData?.getData("text") ?? "").slice(0, 200);
    this.emit("paste_detected", event, { length: sample.length, sample });
  };

  private onCut = (event: ClipboardEvent): void => {
    this.emit("copy_detected", event, { via: "cut" });
  };

  private emit(
    type: "copy_detected" | "paste_detected",
    event: ClipboardEvent,
    extras: Record<string, unknown> = {},
  ): void {
    if (this.prevent) {
      event.preventDefault();
    }
    this.ctx.onEvent({
      type,
      timestamp: Date.now(),
      details: { prevented: this.prevent, ...extras },
    });
  }
}
