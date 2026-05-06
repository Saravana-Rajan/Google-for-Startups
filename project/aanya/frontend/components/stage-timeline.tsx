/**
 * @fileoverview Horizontal scrolling timeline of the 8 hiring stages used on
 * the landing page. Each step is an interactive card with an icon, label,
 * and a short description. The connecting line between stages animates as
 * the section enters the viewport.
 */
"use client";

import { motion, useReducedMotion } from "framer-motion";
import {
  Search,
  FileText,
  Code2,
  Cpu,
  Server,
  Heart,
  FileSignature,
  PartyPopper,
  type LucideIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface Step {
  label: string;
  detail: string;
  Icon: LucideIcon;
  agent: string;
  tone: string;
}

const STEPS: Step[] = [
  {
    label: "Source",
    detail: "Pulls candidates from Naukri, LinkedIn & referrals — ranked by JD fit.",
    Icon: Search,
    agent: "Sourcer",
    // Stage tones flow brand-blue → cyan → teal → emerald → amber → orange,
    // matching the Figma brand+accent color story.
    tone: "from-blue-700 to-indigo-600",
  },
  {
    label: "MCQ",
    detail: "Auto-generated MCQ test, auto-graded, with cheat detection on by default.",
    Icon: FileText,
    agent: "MCQ Generator",
    tone: "from-blue-600 to-blue-500",
  },
  {
    label: "Coding",
    detail: "Live editor + 12 test cases. Scored on correctness, complexity, idiom.",
    Icon: Code2,
    agent: "Coding Evaluator",
    tone: "from-blue-500 to-cyan-500",
  },
  {
    label: "Tech-1",
    detail: "Arjun goes deep on fundamentals, language fluency and live debugging.",
    Icon: Cpu,
    agent: "Arjun",
    tone: "from-cyan-500 to-teal-500",
  },
  {
    label: "Tech-2",
    detail: "Vikram pressure-tests system design, scaling, and operational maturity.",
    Icon: Server,
    agent: "Vikram",
    tone: "from-teal-500 to-emerald-500",
  },
  {
    label: "HR",
    detail: "Ananya reads motivation, comp expectations, notice period — soft-closes.",
    Icon: Heart,
    agent: "Ananya",
    tone: "from-emerald-500 to-amber-500",
  },
  {
    label: "Offer",
    detail: "Compensation modelled on market data, offer letter ready in one click.",
    Icon: FileSignature,
    agent: "Offer Generator",
    tone: "from-amber-500 to-orange-500",
  },
  {
    label: "Day 1",
    detail: "Calendar invites, Slack access, laptop reserved, induction queued.",
    Icon: PartyPopper,
    agent: "Onboarding",
    tone: "from-orange-500 to-amber-400",
  },
];

export function StageTimeline() {
  const reduce = useReducedMotion();

  return (
    <div className="relative">
      {/* Connecting line behind cards */}
      <div className="pointer-events-none absolute left-0 right-0 top-[44px] h-px bg-gradient-to-r from-transparent via-border to-transparent" />

      <div className="overflow-x-auto -mx-4 px-4 pb-2">
        <ol className="flex gap-3 min-w-max">
          {STEPS.map((s, i) => (
            <motion.li
              key={s.label}
              initial={false}
              animate={reduce ? undefined : { opacity: 1, y: 0 }}
              transition={{
                duration: 0.5,
                delay: i * 0.05,
                ease: [0.22, 1, 0.36, 1],
              }}
              className="w-[220px] shrink-0"
            >
              <div className="relative">
                {/* Top icon node */}
                <div className="flex flex-col items-center">
                  <div
                    className={cn(
                      "relative grid h-[88px] w-[88px] place-items-center rounded-2xl",
                      "bg-gradient-to-br text-white shadow-elevated",
                      s.tone,
                    )}
                  >
                    <s.Icon className="h-7 w-7" strokeWidth={1.8} />
                    <span className="absolute -top-2 -right-2 grid h-6 w-6 place-items-center rounded-full bg-card text-[10px] font-bold tabular-nums text-foreground border border-border shadow-soft">
                      {i + 1}
                    </span>
                  </div>
                </div>

                {/* Card body */}
                <div className="mt-4 rounded-xl border border-border/70 bg-card/70 backdrop-blur p-4 transition-colors hover:bg-card hover:border-border">
                  <div className="font-display text-base font-bold tracking-tight">
                    {s.label}
                  </div>
                  <div className="mt-0.5 text-[10px] uppercase tracking-wider font-semibold text-muted-foreground">
                    {s.agent}
                  </div>
                  <p className="mt-2 text-xs text-foreground/75 leading-relaxed">
                    {s.detail}
                  </p>
                </div>
              </div>
            </motion.li>
          ))}
        </ol>
      </div>
    </div>
  );
}
