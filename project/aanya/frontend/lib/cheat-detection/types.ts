/**
 * Shared cheat-detection event types.
 *
 * The string literal union mirrors `aanya/agents/cheat_detector/schemas.py::CheatEventType`
 * — keep both in lockstep when adding a new signal so the backend
 * Pydantic validator does not reject events from the browser.
 */

export type CheatEventType =
  | "tab_switch"
  | "window_blur"
  | "fullscreen_exit"
  | "copy_detected"
  | "paste_detected"
  | "right_click"
  | "dev_tools_open"
  | "unusual_typing_burst"
  | "face_not_visible"
  | "multiple_faces"
  | "no_audio_detected";

export interface CheatEvent {
  /** Discriminator selected from the literal union above. */
  type: CheatEventType;
  /** Milliseconds since the Unix epoch (use `Date.now()`). */
  timestamp: number;
  /** Tracker-specific metadata, e.g. `{ hidden_ms: 4321 }`. */
  details?: Record<string, unknown>;
}

/** Options passed to every sub-tracker constructor. */
export interface TrackerContext {
  roundId: string;
  candidateId: string;
  /** Called by sub-trackers whenever a cheat event is observed. */
  onEvent: (event: CheatEvent) => void;
}

/** Common interface every sub-tracker implements. */
export interface SubTracker {
  start(): void | Promise<void>;
  stop(): void;
}
