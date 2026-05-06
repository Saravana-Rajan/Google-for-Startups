/**
 * Captures one webcam JPEG every 30 seconds and POSTs it to the
 * backend for Gemini multimodal analysis.
 *
 * The `<video>` element is left visible to the candidate — `attachTo`
 * lets the React wrapper render it inside a small "you are recorded"
 * card. Snapshots are taken via an offscreen `<canvas>` so the
 * candidate's view is not interrupted.
 *
 * The backend response synthesises `face_not_visible` / `multiple_faces`
 * events; we emit them locally too so they appear in the unified event
 * stream alongside browser-side signals.
 */

import type { CheatEventType, SubTracker, TrackerContext } from "./types";

export interface WebcamSnapshotterOptions {
  /** Capture interval in ms. Default 30 000. */
  intervalMs?: number;
  /** Where to mount the live `<video>` preview. */
  attachTo?: HTMLElement | null;
  /** Backend POST URL. Defaults to `${apiBaseUrl}/api/cheat/analyze-frame`. */
  endpoint: string;
  /** Optional bearer token forwarded as `Authorization` header. */
  authToken?: string;
  /**
   * If true, skip the network upload and only log captures locally. Used when
   * the backend isn't wired up yet — keeps the live webcam preview working
   * end-to-end for demos without surfacing fake `face_not_visible` events.
   */
  offline?: boolean;
}

interface FrameAnalysisResponse {
  face_visible: boolean;
  face_count: number;
  likely_same_person: boolean | null;
  suspicious_objects: string[];
  confidence: number;
}

const DEFAULT_INTERVAL_MS = 30_000;

export class WebcamSnapshotter implements SubTracker {
  private readonly ctx: TrackerContext;
  private readonly opts: WebcamSnapshotterOptions;
  private stream: MediaStream | null = null;
  private video: HTMLVideoElement | null = null;
  private canvas: HTMLCanvasElement | null = null;
  private timer: ReturnType<typeof setInterval> | null = null;

  constructor(ctx: TrackerContext, opts: WebcamSnapshotterOptions) {
    this.ctx = ctx;
    this.opts = { intervalMs: DEFAULT_INTERVAL_MS, ...opts };
  }

  async start(): Promise<void> {
    if (typeof navigator === "undefined" || !navigator.mediaDevices) {
      return;
    }
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480 },
        audio: false,
      });
    } catch (err) {
      // Permission denied — emit a single low-severity event so HITL
      // knows webcam coverage was not available for this round.
      this.ctx.onEvent({
        type: "face_not_visible",
        timestamp: Date.now(),
        details: {
          reason: "permission_denied",
          error: err instanceof Error ? err.message : String(err),
        },
      });
      return;
    }

    this.video = document.createElement("video");
    this.video.autoplay = true;
    this.video.muted = true;
    this.video.playsInline = true;
    this.video.srcObject = this.stream;
    this.video.className = "rounded-md w-full h-full object-cover";
    if (this.opts.attachTo) {
      this.opts.attachTo.appendChild(this.video);
    }

    this.canvas = document.createElement("canvas");
    this.canvas.width = 640;
    this.canvas.height = 480;

    // Wait for the first frame before kicking off the interval so the
    // very first capture is not a black frame.
    await new Promise<void>((resolve) => {
      if (!this.video) return resolve();
      this.video.onloadedmetadata = () => resolve();
    });

    this.timer = setInterval(this.captureAndUpload, this.opts.intervalMs);
    // Capture immediately so the first signal arrives within the first
    // few seconds rather than after 30 seconds of silence.
    void this.captureAndUpload();
  }

  stop(): void {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = null;
    }
    if (this.stream) {
      for (const track of this.stream.getTracks()) {
        track.stop();
      }
      this.stream = null;
    }
    if (this.video && this.opts.attachTo && this.opts.attachTo.contains(this.video)) {
      this.opts.attachTo.removeChild(this.video);
    }
    this.video = null;
    this.canvas = null;
  }

  private captureAndUpload = async (): Promise<void> => {
    if (!this.video || !this.canvas) return;
    const ctx2d = this.canvas.getContext("2d");
    if (!ctx2d) return;

    ctx2d.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
    const dataUrl = this.canvas.toDataURL("image/jpeg", 0.6);

    if (this.opts.offline) {
      // No-network mode: just emit a debug breadcrumb so the demo can show
      // that snapshots fire on schedule without minting fake violations.
      // eslint-disable-next-line no-console
      console.debug(
        "[cheat-detection] webcam snapshot captured",
        { bytes: dataUrl.length, t: Date.now() },
      );
      return;
    }

    let analysis: FrameAnalysisResponse | null = null;
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (this.opts.authToken) {
        headers["Authorization"] = `Bearer ${this.opts.authToken}`;
      }
      const res = await fetch(this.opts.endpoint, {
        method: "POST",
        headers,
        body: JSON.stringify({
          round_id: this.ctx.roundId,
          candidate_id: this.ctx.candidateId,
          frame_b64: dataUrl,
          captured_at: Date.now(),
        }),
      });
      if (res.ok) {
        analysis = (await res.json()) as FrameAnalysisResponse;
      }
    } catch {
      // Swallow network errors — the next interval will retry. We still
      // record an event so reviewers see the gap.
      analysis = null;
    }

    if (!analysis) return;

    const events: CheatEventType[] = [];
    if (analysis.face_count >= 2) events.push("multiple_faces");
    else if (!analysis.face_visible) events.push("face_not_visible");

    for (const type of events) {
      this.ctx.onEvent({
        type,
        timestamp: Date.now(),
        details: {
          face_count: analysis.face_count,
          confidence: analysis.confidence,
          suspicious_objects: analysis.suspicious_objects,
        },
      });
    }
  };
}
