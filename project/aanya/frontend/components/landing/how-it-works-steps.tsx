/**
 * @fileoverview Five-step "how it actually works" section. Each step is a
 * full-width row with a stylised mini-mockup on the left (alternating sides at
 * lg+) and an explanation on the right. Mockups are pure JSX/SVG so they
 * scale and theme cleanly — no image assets. Reveals fire on mount (no
 * `whileInView` — that caused invisibility bugs at certain viewports).
 */
"use client";

import { motion, useReducedMotion } from "framer-motion";
import {
  ClipboardList,
  Search,
  Code2,
  Video,
  PartyPopper,
  Check,
  ArrowRight,
} from "lucide-react";
import { cn } from "@/lib/utils";

type StepDef = {
  num: string;
  label: string;
  title: string;
  body: string;
  Icon: React.ComponentType<{ className?: string }>;
  tone: string;
  Mockup: React.ComponentType;
};

// ──────────────────────────────────────────────────────────────────
// Step mockups — small product-shaped illustrations
// ──────────────────────────────────────────────────────────────────

function MockJDForm() {
  return (
    <div className="rounded-xl border border-border/60 bg-card p-4 shadow-floating ring-1 ring-black/5 dark:ring-white/5">
      <div className="mb-3 flex items-center justify-between">
        <span className="text-[10px] uppercase tracking-wider font-semibold text-muted-foreground">
          Paste JD
        </span>
        <span className="rounded-full bg-primary/10 px-2 py-0.5 text-[10px] font-semibold text-primary">
          Auto-refining…
        </span>
      </div>
      <div className="space-y-2">
        <div className="h-3 w-3/4 rounded bg-muted" />
        <div className="h-3 w-full rounded bg-muted" />
        <div className="h-3 w-5/6 rounded bg-muted" />
        <div className="h-3 w-2/3 rounded bg-muted" />
        <div className="h-3 w-4/5 rounded bg-muted" />
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {["Go", "Postgres", "Kafka", "AWS", "4–7 yrs", "Bengaluru"].map((s) => (
          <span
            key={s}
            className="rounded-full bg-primary/10 px-2 py-0.5 text-[10px] font-medium text-primary"
          >
            {s}
          </span>
        ))}
      </div>
    </div>
  );
}

function MockSourcing() {
  const platforms = [
    { name: "Naukri", count: 23, tone: "from-blue-600 to-indigo-600" },
    { name: "LinkedIn", count: 18, tone: "from-sky-500 to-blue-500" },
    { name: "Referrals", count: 4, tone: "from-emerald-500 to-teal-500" },
    { name: "Career Site", count: 2, tone: "from-amber-500 to-orange-500" },
  ];
  return (
    <div className="rounded-xl border border-border/60 bg-card p-4 shadow-floating ring-1 ring-black/5 dark:ring-white/5">
      <div className="mb-3 flex items-center justify-between">
        <span className="text-[10px] uppercase tracking-wider font-semibold text-muted-foreground">
          Parallel sourcing
        </span>
        <span className="text-[10px] font-mono text-muted-foreground">4 agents · live</span>
      </div>
      <div className="grid grid-cols-2 gap-2">
        {platforms.map((p, i) => (
          <motion.div
            key={p.name}
            initial={false}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4, delay: 0.1 + i * 0.08 }}
            className={cn(
              "relative overflow-hidden rounded-lg p-3 text-white",
              "bg-gradient-to-br",
              p.tone,
            )}
          >
            <div className="text-[10px] font-semibold opacity-90">{p.name}</div>
            <div className="font-display text-2xl font-bold tabular-nums">{p.count}</div>
            <div className="mt-0.5 text-[9px] opacity-80">candidates</div>
            {/* Soft pulse */}
            <span className="absolute right-2 top-2 inline-flex h-1.5 w-1.5">
              <span className="absolute inset-0 rounded-full bg-white/70 brand-ping" />
              <span className="relative h-1.5 w-1.5 rounded-full bg-white" />
            </span>
          </motion.div>
        ))}
      </div>
    </div>
  );
}

function MockTests() {
  return (
    <div className="rounded-xl border border-border/60 bg-card shadow-floating ring-1 ring-black/5 dark:ring-white/5 overflow-hidden">
      <div className="flex items-center justify-between border-b border-border/60 bg-muted/40 px-3 py-2">
        <span className="text-[10px] font-semibold tracking-wide">Coding Test · Two Sum</span>
        <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-600 dark:text-emerald-400">
          12/12 passed
        </span>
      </div>
      <div className="bg-[#0d1117] p-3 font-mono text-[10px] leading-relaxed text-slate-200">
        <div><span className="text-rose-400">function</span> <span className="text-amber-300">twoSum</span>(<span className="text-sky-300">nums</span>, <span className="text-sky-300">target</span>) {"{"}</div>
        <div className="pl-4"><span className="text-violet-400">const</span> map = <span className="text-rose-400">new</span> Map();</div>
        <div className="pl-4"><span className="text-violet-400">for</span> (<span className="text-violet-400">let</span> i = 0; i {"<"} nums.length; i++) {"{"}</div>
        <div className="pl-8"><span className="text-violet-400">const</span> diff = target - nums[i];</div>
        <div className="pl-8"><span className="text-violet-400">if</span> (map.has(diff)) <span className="text-violet-400">return</span> [map.get(diff), i];</div>
        <div className="pl-8">map.set(nums[i], i);</div>
        <div className="pl-4">{"}"}</div>
        <div>{"}"}</div>
      </div>
      <div className="grid grid-cols-3 gap-2 p-3">
        <div className="rounded bg-emerald-500/10 p-2 text-center">
          <div className="text-[9px] text-muted-foreground">MCQ</div>
          <div className="font-display text-sm font-bold text-emerald-600 dark:text-emerald-400">26/30</div>
        </div>
        <div className="rounded bg-emerald-500/10 p-2 text-center">
          <div className="text-[9px] text-muted-foreground">Coding</div>
          <div className="font-display text-sm font-bold text-emerald-600 dark:text-emerald-400">92/100</div>
        </div>
        <div className="rounded bg-amber-500/10 p-2 text-center">
          <div className="text-[9px] text-muted-foreground">Cheat</div>
          <div className="font-display text-sm font-bold text-amber-600 dark:text-amber-400">clean</div>
        </div>
      </div>
    </div>
  );
}

function MockVideoCall() {
  return (
    <div className="rounded-xl border border-border/60 bg-card shadow-floating ring-1 ring-black/5 dark:ring-white/5 overflow-hidden">
      <div className="flex items-center justify-between border-b border-border/60 bg-muted/40 px-3 py-2">
        <span className="text-[10px] font-semibold tracking-wide">Tech-1 with Arjun · live</span>
        <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/15 px-2 py-0.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
          <span className="h-1.5 w-1.5 rounded-full bg-rose-500" />
          REC
        </span>
      </div>
      <div className="grid grid-cols-2 gap-2 bg-[#0a0e1a] p-3">
        {/* Arjun panel */}
        <div className="relative aspect-video overflow-hidden rounded-md bg-gradient-to-br from-blue-700 to-indigo-700">
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,rgba(255,255,255,0.18),transparent_60%)]" />
          <div className="absolute inset-0 grid place-items-center">
            <div className="grid h-12 w-12 place-items-center rounded-full bg-white/20 backdrop-blur ring-4 ring-white/10 text-white font-display text-xl font-bold">
              A
            </div>
          </div>
          <div className="absolute bottom-1.5 left-1.5 rounded-md bg-black/40 px-1.5 py-0.5 text-[9px] font-medium text-white backdrop-blur">
            Arjun · AI
          </div>
        </div>
        {/* Candidate panel */}
        <div className="relative aspect-video overflow-hidden rounded-md bg-gradient-to-br from-slate-700 to-slate-900">
          <div className="absolute inset-0 grid place-items-center">
            <div className="grid h-12 w-12 place-items-center rounded-full bg-white/15 text-white font-display text-xl font-bold">
              KI
            </div>
          </div>
          <div className="absolute bottom-1.5 left-1.5 rounded-md bg-black/40 px-1.5 py-0.5 text-[9px] font-medium text-white backdrop-blur">
            Karthik I.
          </div>
          {/* Mic + cam pills */}
          <div className="absolute right-1.5 top-1.5 flex gap-1">
            <span className="h-3 w-3 rounded-full bg-emerald-500/80" />
            <span className="h-3 w-3 rounded-full bg-emerald-500/80" />
          </div>
        </div>
      </div>
      <div className="flex items-center gap-2 px-3 py-2 text-[10px] text-muted-foreground">
        <span className="h-1 flex-1 rounded-full bg-muted">
          <span className="block h-1 w-3/5 rounded-full bg-primary" />
        </span>
        <span className="font-mono tabular-nums">14:32</span>
      </div>
    </div>
  );
}

function MockOffer() {
  return (
    <div className="rounded-xl border border-border/60 bg-card p-4 shadow-floating ring-1 ring-black/5 dark:ring-white/5">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-[10px] uppercase tracking-wider font-semibold text-muted-foreground">
          Offer Letter · drafted
        </span>
        <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-600 dark:text-emerald-400">
          Ready
        </span>
      </div>
      <div className="rounded-lg border border-border/60 bg-gradient-to-br from-background via-background to-muted/40 p-3">
        <div className="font-display text-sm font-bold tracking-tight">Anjali Reddy</div>
        <div className="text-[10px] text-muted-foreground">Full-Stack Developer · Acme Tech Bangalore</div>
        <div className="mt-2.5 flex items-end gap-1.5">
          <span className="font-display text-2xl font-bold tabular-nums">₹18.5</span>
          <span className="text-[10px] text-muted-foreground pb-1">LPA fixed</span>
        </div>
      </div>
      <div className="mt-3 space-y-1.5">
        {[
          "Bank KYC verified",
          "MacBook Pro M3 reserved",
          "Slack + email queued for Day 1",
        ].map((t) => (
          <div key={t} className="flex items-center gap-2 text-[10px]">
            <span className="grid h-3.5 w-3.5 place-items-center rounded-full bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
              <Check className="h-2.5 w-2.5" strokeWidth={3} />
            </span>
            <span className="text-foreground/80">{t}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

const STEPS: StepDef[] = [
  {
    num: "01",
    label: "Intake",
    title: "HR pastes a JD. Gemini refines it.",
    body: "Drop a paragraph or a 2-page brief — HireJays standardises it into a hiring rubric, salary band, and required skills before a single agent moves.",
    Icon: ClipboardList,
    tone: "from-blue-700 to-indigo-700",
    Mockup: MockJDForm,
  },
  {
    num: "02",
    label: "Sourcing",
    title: "Four agents source from four platforms — in parallel.",
    body: "Naukri, LinkedIn, your career site, and your referral graph. Resumes are de-duped, scored against the rubric, and only the top 30% advance.",
    Icon: Search,
    tone: "from-indigo-600 to-sky-500",
    Mockup: MockSourcing,
  },
  {
    num: "03",
    label: "Screening",
    title: "MCQ + coding tests, with cheat-detection on by default.",
    body: "Auto-generated, role-specific MCQ. Live coding editor with 12 deterministic test cases. Tab-switching, copy-paste, and webcam absence are all logged.",
    Icon: Code2,
    tone: "from-sky-500 to-cyan-500",
    Mockup: MockTests,
  },
  {
    num: "04",
    label: "Interviews",
    title: "Arjun, Vikram & Ananya conduct live video interviews.",
    body: "Three named AI personas — voiced via HeyGen, scored against the same rubric. Tech-1, Tech-2 and HR rounds done on Google Meet. Calendar invites auto-sent.",
    Icon: Video,
    tone: "from-teal-500 to-emerald-500",
    Mockup: MockVideoCall,
  },
  {
    num: "05",
    label: "Offer & Day-1",
    title: "Offer + onboarding auto-completes.",
    body: "Offer letter generated against market data. KYC verified. Laptop & assets reserved. Slack + email scheduled for Day 1. Human signs off in one click.",
    Icon: PartyPopper,
    tone: "from-amber-500 to-orange-500",
    Mockup: MockOffer,
  },
];

export function HowItWorksSteps() {
  const reduce = useReducedMotion();

  return (
    <section
      id="how"
      className="relative overflow-hidden border-b border-border bg-background"
    >
      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <div className="mx-auto max-w-2xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted/60 px-2.5 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
              How it actually works
            </span>
            <h2 className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground">
              Five steps. <span className="text-muted-foreground">No spreadsheets.</span>
            </h2>
            <p className="mt-5 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-xl mx-auto">
              Every step is owned by a specialised agent. Hand-offs are clean,
              there&apos;s a paper trail at each step, and a human is escalated
              to only on edge cases.
            </p>
          </div>

          <ol className="mt-12 md:mt-14 lg:mt-16 space-y-16 md:space-y-20 lg:space-y-24">
            {STEPS.map((s, i) => {
              const reverse = i % 2 === 1;
              return (
                <li key={s.num} className="relative">
                  {/* Connector spine on lg+ */}
                  {i < STEPS.length - 1 && (
                    <div
                      aria-hidden
                      className="absolute left-1/2 top-full hidden h-16 -translate-x-1/2 lg:block"
                    >
                      <div className="h-full w-px bg-gradient-to-b from-border to-transparent" />
                    </div>
                  )}
                  <div
                    className={cn(
                      "grid grid-cols-1 lg:grid-cols-2 gap-8 lg:gap-16 items-center",
                    )}
                  >
                    {/* Mockup */}
                    <motion.div
                      initial={false}
                      animate={reduce ? undefined : { opacity: 1, y: 0, scale: 1 }}
                      transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
                      className={cn(
                        "relative",
                        reverse && "lg:order-2",
                      )}
                    >
                      {/* Soft single brand-tinted glow — no rainbow gradient */}
                      <div
                        aria-hidden
                        className="absolute -inset-6 -z-10 rounded-3xl blur-2xl opacity-40 bg-[radial-gradient(ellipse_70%_60%_at_50%_50%,hsl(var(--primary)/0.20),transparent_70%)]"
                      />
                      <s.Mockup />
                    </motion.div>

                    {/* Copy */}
                    <motion.div
                      initial={false}
                      animate={reduce ? undefined : { opacity: 1, y: 0 }}
                      transition={{ duration: 0.6, delay: 0.06, ease: [0.22, 1, 0.36, 1] }}
                      className={cn(reverse && "lg:order-1")}
                    >
                      <div className="flex items-center gap-3">
                        <span className="grid h-11 w-11 place-items-center rounded-xl bg-primary/10 text-primary ring-1 ring-primary/20 shrink-0">
                          <s.Icon className="h-5 w-5" />
                        </span>
                        <div className="flex flex-col">
                          <span className="font-mono text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
                            Step {s.num} · {s.label}
                          </span>
                        </div>
                      </div>
                      <h3 className="font-display mt-4 text-xl md:text-2xl lg:text-[28px] font-semibold tracking-[-0.02em] leading-[1.2] text-foreground">
                        {s.title}
                      </h3>
                      <p className="mt-4 text-base md:text-lg text-muted-foreground leading-[1.55]">
                        {s.body}
                      </p>
                      <div className="mt-6 inline-flex items-center gap-1.5 text-xs font-semibold text-primary">
                        <span>{i === STEPS.length - 1 ? "Day 1 ready" : "Hands-off"}</span>
                        <ArrowRight className="h-3.5 w-3.5" />
                      </div>
                    </motion.div>
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </section>
  );
}
