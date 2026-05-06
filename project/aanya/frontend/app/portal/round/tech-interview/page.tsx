/**
 * @fileoverview Tech interview — Round 3 video-call style UI for the AI
 * avatar interviewer (Arjun, Senior Backend Engineer). Pure-frontend mock:
 * no real HeyGen video, no real STT — the avatar is a stylised SVG persona
 * with CSS/framer-motion driven "speaking" + "breathing" animations, and
 * the transcript is pre-populated and replayed turn-by-turn so the demo
 * always lands the same way.
 *
 * Layout (full viewport, MCQ-style focus mode — no surrounding chrome):
 *   ┌─ TopBar ────────────────────────────────────────────────────────────┐
 *   │ HMark · Tech Interview · Round 3 with Arjun     45:00   End interv. │
 *   ├──────────────────────────────────────┬──────────────────────────────┤
 *   │ LEFT 60%                             │ RIGHT 40%                    │
 *   │ Avatar frame (16:9):                 │ Live transcript pane:        │
 *   │  - 320x320 gradient avatar           │  - Header                    │
 *   │  - Pulsing ring while speaking       │  - Stream of message cards   │
 *   │  - Audio waveform bars               │  - Auto-scrolls to bottom    │
 *   │  - Name + role label                 │  - Live evaluation metrics   │
 *   │  - Mic / Video / Captions controls   │    (clarity, depth, signals) │
 *   ├──────────────────────────────────────┴──────────────────────────────┤
 *   │ BottomBar: PiP webcam · "Live · Recording" · "?" help               │
 *   └─────────────────────────────────────────────────────────────────────┘
 *
 * Wrapped in <CheatMonitor> so the candidate's webcam consent + bottom-right
 * preview matches the MCQ and coding rounds.
 *
 * Style: dark-mode-only (zoom-call vibe). Uses brand color #1447e6 for the
 * primary accents and the figma-aligned hairline shadow. Inter font through
 * the project's font stack.
 */
"use client";

import {
  Suspense,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  Captions,
  CaptionsOff,
  CircleDot,
  HelpCircle,
  Loader2,
  Mic,
  MicOff,
  PhoneOff,
  Pin,
  Video as VideoIcon,
  VideoOff,
} from "lucide-react";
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
import { HMark } from "@/components/h-mark";
import { CheatMonitor, CheatMonitorHeaderBadge } from "@/components/cheat-monitor";
import {
  currentCandidate,
  mockTechInterviewSession,
  type InterviewTurn,
} from "@/lib/mock-data";
import { cn } from "@/lib/utils";

const SPEAK_TURN_MS = 4000; // how long Arjun "talks" before turn flips
const LISTEN_TURN_MS = 4500; // how long the candidate "talks" before flip
const TRANSCRIPT_REVEAL_MS = 3200; // delay before next transcript card slides in

function fmtClock(totalSeconds: number): string {
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

// ---------------------------------------------------------------------------
// Avatar frame — stylised SVG persona for Arjun. Pure CSS/framer-motion;
// no external video. The "breathing" loop runs forever; the "speaking" pulse
// only runs while `speaking` is true.
// ---------------------------------------------------------------------------
interface AvatarFrameProps {
  speaking: boolean;
  videoMuted: boolean;
  captionsOn: boolean;
  liveCaption: string | null;
}

function AvatarFrame({
  speaking,
  videoMuted,
  captionsOn,
  liveCaption,
}: AvatarFrameProps) {
  return (
    <div className="relative w-full aspect-video rounded-2xl overflow-hidden bg-gradient-to-br from-zinc-900 via-zinc-950 to-black ring-1 ring-white/5 shadow-figma-md">
      {/* Subtle conference-room ambient grid */}
      <div
        className="absolute inset-0 opacity-[0.06]"
        style={{
          backgroundImage:
            "radial-gradient(circle at 1px 1px, rgba(255,255,255,0.6) 1px, transparent 0)",
          backgroundSize: "28px 28px",
        }}
        aria-hidden
      />

      {/* Vignette */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,0.55) 100%)",
        }}
        aria-hidden
      />

      {/* Avatar disc */}
      <div className="absolute inset-0 grid place-items-center">
        {videoMuted ? (
          <div className="text-center text-zinc-500">
            <div className="grid h-24 w-24 mx-auto place-items-center rounded-full bg-zinc-800/80 ring-1 ring-white/10">
              <VideoOff className="h-9 w-9" />
            </div>
            <div className="mt-3 text-xs uppercase tracking-wider">
              Video paused for Arjun
            </div>
          </div>
        ) : (
          <ArjunAvatar speaking={speaking} />
        )}
      </div>

      {/* Audio waveform — bottom of frame */}
      <div className="absolute inset-x-0 bottom-0 px-6 pb-5 pt-12 bg-gradient-to-t from-black/70 via-black/30 to-transparent">
        <Waveform speaking={speaking} />
        <div className="mt-3 flex items-center justify-between">
          <div>
            <div className="font-display text-base font-semibold text-white">
              Arjun
            </div>
            <div className="text-[11px] text-zinc-400">
              Senior Backend Engineer · India
            </div>
          </div>
          {speaking ? (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-500/15 px-2 py-1 text-[10px] font-medium text-blue-300 ring-1 ring-blue-400/30">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inset-0 rounded-full bg-blue-400 brand-ping" />
                <span className="relative h-1.5 w-1.5 rounded-full bg-blue-400" />
              </span>
              Speaking
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 px-2 py-1 text-[10px] font-medium text-amber-300 ring-1 ring-amber-400/30">
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-pulse" />
              Listening
            </span>
          )}
        </div>
      </div>

      {/* Live caption strip */}
      <AnimatePresence>
        {captionsOn && liveCaption && (
          <motion.div
            key={liveCaption}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.25 }}
            className="absolute inset-x-6 bottom-32 mx-auto max-w-xl rounded-md bg-black/70 px-3 py-2 text-center text-[13px] leading-snug text-white backdrop-blur-sm ring-1 ring-white/10"
          >
            {liveCaption}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Pin / connection chip */}
      <div className="absolute top-3 left-3 inline-flex items-center gap-1.5 rounded-md bg-black/50 px-2 py-1 text-[10px] font-medium text-white/80 backdrop-blur ring-1 ring-white/10">
        <Pin className="h-3 w-3" />
        Pinned · 1080p
      </div>
    </div>
  );
}

function ArjunAvatar({ speaking }: { speaking: boolean }) {
  return (
    <div className="relative">
      {/* Soft outer halo */}
      <motion.div
        className="absolute -inset-10 rounded-full"
        style={{
          background:
            "radial-gradient(circle, rgba(20,71,230,0.28) 0%, rgba(20,71,230,0) 70%)",
        }}
        animate={{
          opacity: speaking ? [0.5, 0.9, 0.5] : 0.35,
          scale: speaking ? [0.95, 1.05, 0.95] : 1,
        }}
        transition={{
          duration: 1.6,
          ease: "easeInOut",
          repeat: Infinity,
        }}
        aria-hidden
      />

      {/* Pulsing ring — only while speaking */}
      <AnimatePresence>
        {speaking && (
          <motion.div
            key="pulse"
            initial={{ opacity: 0.7, scale: 1 }}
            animate={{ opacity: 0, scale: 1.35 }}
            exit={{ opacity: 0 }}
            transition={{
              duration: 1.4,
              repeat: Infinity,
              ease: "easeOut",
            }}
            className="absolute inset-0 rounded-full ring-2 ring-blue-400/60"
            aria-hidden
          />
        )}
      </AnimatePresence>

      {/* Breathing avatar disc */}
      <motion.div
        className="relative grid h-[280px] w-[280px] sm:h-[320px] sm:w-[320px] place-items-center rounded-full text-white shadow-[0_18px_60px_-12px_rgba(20,71,230,0.6)]"
        style={{
          background:
            "conic-gradient(from 200deg at 50% 50%, #1447e6 0%, #4338ca 35%, #1447e6 70%, #6366f1 100%)",
        }}
        animate={{ scale: [1.0, 1.02, 1.0] }}
        transition={{
          duration: 4.2,
          ease: "easeInOut",
          repeat: Infinity,
        }}
      >
        {/* Inner ring lines for character */}
        <div className="absolute inset-3 rounded-full ring-1 ring-white/15" />
        <div className="absolute inset-7 rounded-full ring-1 ring-white/10" />
        {/* Initial */}
        <span className="font-display text-[120px] font-bold leading-none tracking-tight drop-shadow-[0_2px_8px_rgba(0,0,0,0.4)] select-none">
          A
        </span>
      </motion.div>
    </div>
  );
}

// Audio waveform — 24 bars that "dance" when `speaking`, sit flat otherwise.
function Waveform({ speaking }: { speaking: boolean }) {
  // Pre-randomised heights so each bar feels organic but stable across re-
  // renders. The animation just scales each bar's Y value.
  const bars = useMemo(
    () =>
      Array.from({ length: 28 }, (_, i) => ({
        seed: 0.35 + ((i * 37) % 65) / 100,
        delay: (i * 0.05) % 0.45,
      })),
    [],
  );

  return (
    <div className="flex items-end justify-center gap-[3px] h-12">
      {bars.map((b, i) => (
        <motion.span
          key={i}
          className="w-[3px] rounded-full bg-blue-400/80"
          initial={false}
          animate={
            speaking
              ? {
                  scaleY: [b.seed * 0.4, b.seed * 1.4, b.seed * 0.7, b.seed * 1.2],
                  opacity: [0.6, 1, 0.7, 0.9],
                }
              : { scaleY: 0.18, opacity: 0.35 }
          }
          transition={{
            duration: 0.9 + b.seed * 0.5,
            ease: "easeInOut",
            repeat: speaking ? Infinity : 0,
            delay: b.delay,
          }}
          style={{
            height: 36,
            transformOrigin: "bottom center",
          }}
        />
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Live evaluation metric cards — animated counters that drift toward their
// target value so the panel feels alive.
// ---------------------------------------------------------------------------
interface MetricCardProps {
  label: string;
  value: string;
  caption?: string;
  tone: "primary" | "amber" | "emerald";
}

function MetricCard({ label, value, caption, tone }: MetricCardProps) {
  const toneClasses = {
    primary: "from-blue-500/15 to-blue-500/5 ring-blue-400/30 text-blue-300",
    amber:
      "from-amber-500/15 to-amber-500/5 ring-amber-400/30 text-amber-300",
    emerald:
      "from-emerald-500/15 to-emerald-500/5 ring-emerald-400/30 text-emerald-300",
  }[tone];

  return (
    <div
      className={cn(
        "rounded-xl bg-gradient-to-br ring-1 p-3 shadow-figma-xs",
        toneClasses,
      )}
    >
      <div className="text-[10px] uppercase tracking-wider font-semibold text-white/50">
        {label}
      </div>
      <div className="mt-1 font-display text-lg font-bold tabular-nums text-white">
        {value}
      </div>
      {caption && (
        <div className="text-[10px] text-white/55 mt-0.5">{caption}</div>
      )}
    </div>
  );
}

function useTickingNumber(target: number, step = 0.02): number {
  const [v, setV] = useState(target * 0.85);
  useEffect(() => {
    const t = setInterval(() => {
      setV((prev) => {
        const delta = target - prev;
        // Drift in tiny increments + tiny jitter so the number feels live.
        const jitter = (Math.random() - 0.5) * step * 2;
        const next = prev + delta * 0.18 + jitter;
        return Math.max(0, Math.min(10, next));
      });
    }, 1500);
    return () => clearInterval(t);
  }, [target, step]);
  return v;
}

function useTickingPct(target: number): number {
  const [v, setV] = useState(target - 6);
  useEffect(() => {
    const t = setInterval(() => {
      setV((prev) => {
        const delta = target - prev;
        const jitter = (Math.random() - 0.5) * 1.4;
        const next = prev + delta * 0.22 + jitter;
        return Math.max(60, Math.min(99, next));
      });
    }, 1800);
    return () => clearInterval(t);
  }, [target]);
  return v;
}

// ---------------------------------------------------------------------------
// Transcript pane — replays the mocked turns one by one, pinned to bottom.
// ---------------------------------------------------------------------------
interface TranscriptProps {
  visibleTurns: InterviewTurn[];
}

function Transcript({ visibleTurns }: TranscriptProps) {
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [visibleTurns.length]);

  return (
    <div
      ref={scrollRef}
      className="flex-1 min-h-0 overflow-y-auto px-4 py-4 space-y-3"
      role="log"
      aria-live="polite"
      aria-label="Live interview transcript"
    >
      <AnimatePresence initial={false}>
        {visibleTurns.map((turn) => {
          const isArjun = turn.speaker === "arjun";
          return (
            <motion.div
              key={turn.id}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
              className={cn(
                "rounded-xl p-3 ring-1 shadow-figma-xs",
                isArjun
                  ? "bg-blue-500/10 ring-blue-400/20"
                  : "bg-zinc-800/60 ring-white/5",
              )}
            >
              <div className="flex items-center justify-between mb-1.5">
                <div className="flex items-center gap-2">
                  <div
                    className={cn(
                      "grid h-5 w-5 place-items-center rounded-full text-[10px] font-bold",
                      isArjun
                        ? "bg-blue-600 text-white"
                        : "bg-amber-500 text-zinc-950",
                    )}
                  >
                    {isArjun ? "A" : "K"}
                  </div>
                  <span
                    className={cn(
                      "text-xs font-semibold",
                      isArjun ? "text-blue-200" : "text-amber-200",
                    )}
                  >
                    {turn.speakerName}
                  </span>
                </div>
                <span className="font-mono text-[10px] text-white/40 tabular-nums">
                  {turn.timestamp}
                </span>
              </div>
              <p className="text-[13px] leading-relaxed text-white/85">
                {turn.text}
              </p>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------
function TechInterviewPageInner() {
  const router = useRouter();
  // Subscribe to search params so the page hydrates inside the Suspense
  // boundary; the round id stays available for a future real-data wiring
  // even though the mock avatar doesn't fetch anything yet.
  useSearchParams();

  const session = mockTechInterviewSession;
  const totalSeconds = session.durationSeconds;

  const [secondsLeft, setSecondsLeft] = useState(totalSeconds);
  const [micMuted, setMicMuted] = useState(false);
  const [videoMuted, setVideoMuted] = useState(false);
  const [captionsOn, setCaptionsOn] = useState(true);
  const [endOpen, setEndOpen] = useState(false);
  const [endLoading, setEndLoading] = useState(false);

  // Replay state — start with the first turn already on screen, then reveal
  // turns one at a time on a steady cadence so the demo feels live.
  const [revealedCount, setRevealedCount] = useState(1);
  // The current "speaker" — drives avatar pulse + waveform.
  const [arjunSpeaking, setArjunSpeaking] = useState(true);

  // Countdown
  useEffect(() => {
    const t = setInterval(() => {
      setSecondsLeft((s) => Math.max(0, s - 1));
    }, 1000);
    return () => clearInterval(t);
  }, []);

  // Reveal transcript turns over time. Pacing is slightly faster than the
  // speak/listen swap so the chat catches up to the speaker.
  useEffect(() => {
    if (revealedCount >= session.turns.length) return;
    const nextTurn = session.turns[revealedCount];
    const ms = nextTurn?.speaker === "arjun" ? TRANSCRIPT_REVEAL_MS : TRANSCRIPT_REVEAL_MS - 600;
    const t = setTimeout(() => {
      setRevealedCount((c) => Math.min(session.turns.length, c + 1));
    }, ms);
    return () => clearTimeout(t);
  }, [revealedCount, session.turns]);

  // Avatar speaking toggle — flip Arjun ↔ candidate every few seconds. Length
  // depends on whose "turn" it is so the rhythm matches a real interview.
  useEffect(() => {
    const ms = arjunSpeaking ? SPEAK_TURN_MS : LISTEN_TURN_MS;
    const t = setTimeout(() => setArjunSpeaking((v) => !v), ms);
    return () => clearTimeout(t);
  }, [arjunSpeaking]);

  const visibleTurns = session.turns.slice(0, revealedCount);
  const lastArjunTurn = useMemo(
    () =>
      [...visibleTurns].reverse().find((t) => t.speaker === "arjun") ?? null,
    [visibleTurns],
  );
  const liveCaption =
    arjunSpeaking && lastArjunTurn ? lastArjunTurn.text : null;

  // Animated metric values
  const clarity = useTickingNumber(session.liveMetrics.communicationClarity);
  const depth = useTickingNumber(session.liveMetrics.technicalDepth);
  const faceVisible = useTickingPct(session.liveMetrics.faceVisible);
  const eyeContact = useTickingPct(session.liveMetrics.eyeContact);

  const onEndInterview = useCallback(() => {
    setEndLoading(true);
    setTimeout(() => {
      toast.success("Interview ended — Arjun will share feedback shortly.");
      router.push("/portal");
    }, 600);
  }, [router]);

  return (
    <div className="dark fixed inset-0 z-50 flex flex-col bg-zinc-950 text-zinc-100 overflow-hidden">
      {/* Top bar */}
      <header className="flex items-center justify-between gap-4 border-b border-white/5 bg-zinc-900/60 backdrop-blur px-4 md:px-6 py-3">
        <div className="flex items-center gap-3 min-w-0">
          <HMark size={20} />
          <span className="font-display font-bold text-sm hidden sm:inline">
            HireJays
          </span>
          <span className="text-zinc-500 hidden sm:inline">·</span>
          <span className="text-sm font-medium truncate">
            Tech Interview · Round 3 with Arjun
          </span>
        </div>
        <div className="flex items-center gap-2">
          <CheatMonitorHeaderBadge className="hidden md:inline-flex" />
          <div
            className={cn(
              "flex items-center gap-2 rounded-lg border px-3 py-1.5 font-mono tabular-nums text-sm transition-colors",
              secondsLeft < 5 * 60
                ? "border-rose-500/40 bg-rose-500/10 text-rose-300"
                : "border-white/10 bg-white/5 text-zinc-200",
            )}
            aria-live="polite"
            aria-label="Time remaining"
          >
            <CircleDot className="h-3.5 w-3.5" />
            <span className="font-semibold">{fmtClock(secondsLeft)}</span>
          </div>
          <Button
            onClick={() => setEndOpen(true)}
            className="gap-1.5 bg-rose-600 hover:bg-rose-700 text-white"
          >
            <PhoneOff className="h-4 w-4" />
            End interview
          </Button>
        </div>
      </header>

      {/* Main grid: avatar (LEFT 60%) | transcript (RIGHT 40%) */}
      <main className="flex-1 grid grid-cols-1 lg:grid-cols-[3fr_2fr] overflow-hidden divide-y lg:divide-y-0 lg:divide-x divide-white/5">
        {/* LEFT — avatar + controls */}
        <section className="flex flex-col min-h-0 overflow-y-auto p-4 md:p-6">
          <div className="mx-auto w-full max-w-3xl">
            <AvatarFrame
              speaking={arjunSpeaking}
              videoMuted={videoMuted}
              captionsOn={captionsOn}
              liveCaption={liveCaption}
            />

            {/* Controls */}
            <div className="mt-5 flex items-center justify-center gap-3">
              <ControlButton
                active={!micMuted}
                onClick={() => {
                  setMicMuted((v) => !v);
                  toast.info(micMuted ? "Mic on" : "Mic muted");
                }}
                label={micMuted ? "Unmute mic" : "Mute mic"}
                variant={micMuted ? "danger" : "neutral"}
                Icon={micMuted ? MicOff : Mic}
              />
              <ControlButton
                active={!videoMuted}
                onClick={() => {
                  setVideoMuted((v) => !v);
                  toast.info(
                    videoMuted ? "Your video is on" : "Your video is paused",
                  );
                }}
                label={videoMuted ? "Resume video" : "Pause video"}
                variant={videoMuted ? "danger" : "neutral"}
                Icon={videoMuted ? VideoOff : VideoIcon}
              />
              <ControlButton
                active={captionsOn}
                onClick={() => setCaptionsOn((v) => !v)}
                label={captionsOn ? "Hide captions" : "Show captions"}
                variant={captionsOn ? "primary" : "neutral"}
                Icon={captionsOn ? Captions : CaptionsOff}
              />
            </div>

            <p className="mt-6 text-center text-[11px] text-zinc-500">
              Topic · {session.topic}
            </p>
          </div>
        </section>

        {/* RIGHT — transcript + live metrics */}
        <aside className="flex flex-col min-h-0 bg-zinc-900/40">
          <div className="px-4 py-3 border-b border-white/5">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-[10px] uppercase tracking-wider font-semibold text-blue-300">
                  Live transcript
                </div>
                <div className="text-xs text-zinc-400 mt-0.5">
                  {visibleTurns.length} of {session.turns.length} turns
                </div>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-500/15 px-2 py-1 text-[10px] font-medium text-rose-300 ring-1 ring-rose-400/30">
                <span className="relative flex h-1.5 w-1.5">
                  <span className="absolute inset-0 rounded-full bg-rose-400 brand-ping" />
                  <span className="relative h-1.5 w-1.5 rounded-full bg-rose-400" />
                </span>
                Recording
              </span>
            </div>
          </div>

          <Transcript visibleTurns={visibleTurns} />

          {/* Live evaluation metrics */}
          <div className="border-t border-white/5 px-4 py-3 bg-zinc-950/60">
            <div className="text-[10px] uppercase tracking-wider font-semibold text-zinc-500 mb-2">
              Live evaluation · Arjun
            </div>
            <div className="grid grid-cols-3 gap-2">
              <MetricCard
                label="Clarity"
                value={`${clarity.toFixed(1)}/10`}
                caption="Communication"
                tone="primary"
              />
              <MetricCard
                label="Depth"
                value={`${depth.toFixed(1)}/10`}
                caption="Technical"
                tone="amber"
              />
              <MetricCard
                label="Signals"
                value={`${Math.round(faceVisible)}%`}
                caption={`${Math.round(eyeContact)}% eye contact`}
                tone="emerald"
              />
            </div>
          </div>
        </aside>
      </main>

      {/* Bottom bar */}
      <footer className="flex items-center justify-between gap-3 border-t border-white/5 bg-zinc-900/60 backdrop-blur px-4 md:px-6 py-2.5">
        <div className="flex items-center gap-2 text-[11px] text-zinc-400">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-500/15 px-2 py-1 font-medium text-rose-300 ring-1 ring-rose-400/30">
            <span className="relative flex h-1.5 w-1.5">
              <span className="absolute inset-0 rounded-full bg-rose-400 brand-ping" />
              <span className="relative h-1.5 w-1.5 rounded-full bg-rose-400" />
            </span>
            Live · Recording
          </span>
          <span className="hidden md:inline">
            · End-to-end encrypted · Stored 30 days
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8 rounded-full text-zinc-400 hover:text-white hover:bg-white/5"
            aria-label="Help"
            onClick={() =>
              toast.info(
                "Speak naturally — Arjun listens, transcribes, and follows up.",
              )
            }
          >
            <HelpCircle className="h-4 w-4" />
          </Button>
        </div>
      </footer>

      {/* End-interview confirmation */}
      <Dialog open={endOpen} onOpenChange={setEndOpen}>
        <DialogContent className="sm:max-w-sm bg-zinc-950 text-zinc-100 border-white/10">
          <DialogHeader>
            <DialogTitle>End the interview?</DialogTitle>
            <DialogDescription className="text-zinc-400">
              You can't rejoin once it ends. Arjun will share written feedback
              within 24 hours either way.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="gap-2 sm:gap-2">
            <Button
              variant="outline"
              className="border-white/10 bg-white/5 text-white hover:bg-white/10"
              onClick={() => setEndOpen(false)}
              disabled={endLoading}
            >
              Keep going
            </Button>
            <Button
              className="bg-rose-600 hover:bg-rose-700 text-white gap-1.5"
              onClick={onEndInterview}
              disabled={endLoading}
            >
              {endLoading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <PhoneOff className="h-4 w-4" />
              )}
              End interview
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

interface ControlButtonProps {
  active: boolean;
  onClick: () => void;
  label: string;
  Icon: React.ComponentType<{ className?: string }>;
  variant: "neutral" | "primary" | "danger";
}

function ControlButton({
  active,
  onClick,
  label,
  Icon,
  variant,
}: ControlButtonProps) {
  const variantClass = {
    neutral: "bg-white/5 text-zinc-200 hover:bg-white/10 ring-white/10",
    primary:
      "bg-blue-600 text-white hover:bg-blue-700 ring-blue-400/40 shadow-[0_4px_18px_-6px_rgba(20,71,230,0.65)]",
    danger:
      "bg-rose-600 text-white hover:bg-rose-700 ring-rose-400/40 shadow-[0_4px_18px_-6px_rgba(244,63,94,0.55)]",
  }[variant];

  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      aria-pressed={active}
      title={label}
      className={cn(
        "grid h-12 w-12 place-items-center rounded-full ring-1 transition-colors",
        variantClass,
      )}
    >
      <Icon className="h-5 w-5" />
    </button>
  );
}

export default function TechInterviewPage() {
  // The CheatMonitor wraps the entire page so the candidate's webcam preview,
  // consent flow, and "Monitored" badge match the MCQ + coding rounds. We
  // use the mock current-candidate id since this page is part of the
  // candidate portal demo.
  return (
    <Suspense
      fallback={
        <div className="dark fixed inset-0 z-50 grid place-items-center bg-zinc-950 text-zinc-300">
          <div className="flex items-center gap-2 text-sm">
            <Loader2 className="h-4 w-4 animate-spin" /> Joining the interview…
          </div>
        </div>
      }
    >
      <CheatMonitor
        roundId="tech-interview-demo"
        candidateId={currentCandidate.id}
      >
        <TechInterviewPageInner />
      </CheatMonitor>
    </Suspense>
  );
}
