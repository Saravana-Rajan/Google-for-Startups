/**
 * @fileoverview Persona card — Figma-aligned restraint.
 *
 * Displays one named AI interviewer (Arjun, Vikram, Ananya). The previous
 * version had a tall multi-color gradient header, dot-pattern overlay,
 * floating orbs, and big colored glow shadows — which read as "AI demo".
 * This version uses the Figma card pattern: flat white surface, thin border,
 * single colored accent stripe at the top, restrained 56px square avatar.
 *
 * IMPORTANT — Tailwind v4 JIT note:
 *   Persona-keyed classnames are kept as static literal lookup tables so the
 *   JIT picks up every utility (Vikram's teal/sky combo previously got
 *   tree-shaken because no other file referenced those classes).
 */
"use client";

import { motion } from "framer-motion";
import { Check, PlayCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import type { InterviewerPersona } from "@/lib/mock-data";

interface PersonaCardProps {
  persona: InterviewerPersona;
  /** Used by parent stagger; passed through to motion.div. */
  index?: number;
  className?: string;
  /** Show a decorative "Watch a 30-second clip" hint. */
  showClipHint?: boolean;
}

// Top accent bar — a thin 4px colored ribbon at the top of the card. Solid
// brand-style colors per persona (no rainbow gradient).
const PERSONA_ACCENT: Record<InterviewerPersona["id"], string> = {
  arjun: "bg-blue-600",
  vikram: "bg-teal-600",
  ananya: "bg-amber-500",
};

// Avatar block — kept as a single solid color chip for restraint.
const PERSONA_AVATAR: Record<InterviewerPersona["id"], string> = {
  arjun: "bg-blue-600 text-white",
  vikram: "bg-teal-600 text-white",
  ananya: "bg-amber-500 text-white",
};

// Soft tinted halo behind the avatar — readable but quiet.
const PERSONA_HALO: Record<InterviewerPersona["id"], string> = {
  arjun: "bg-blue-50 dark:bg-blue-500/10",
  vikram: "bg-teal-50 dark:bg-teal-500/10",
  ananya: "bg-amber-50 dark:bg-amber-500/10",
};

// Role badge tint — picks up the persona color in chip form.
const PERSONA_ROLE_BADGE: Record<InterviewerPersona["id"], string> = {
  arjun: "bg-blue-50 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300 ring-1 ring-blue-200 dark:ring-blue-500/30",
  vikram: "bg-teal-50 text-teal-700 dark:bg-teal-500/15 dark:text-teal-300 ring-1 ring-teal-200 dark:ring-teal-500/30",
  ananya: "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300 ring-1 ring-amber-200 dark:ring-amber-500/30",
};

export function PersonaCard({
  persona,
  index = 0,
  className,
  showClipHint = true,
}: PersonaCardProps) {
  const accent = PERSONA_ACCENT[persona.id];
  const avatar = PERSONA_AVATAR[persona.id];
  const halo = PERSONA_HALO[persona.id];
  const roleBadge = PERSONA_ROLE_BADGE[persona.id];

  return (
    <motion.article
      initial={false}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: index * 0.06, ease: [0.22, 1, 0.36, 1] }}
      whileHover={{ y: -4, transition: { duration: 0.2 } }}
      className={cn(
        "group relative flex h-full flex-col overflow-hidden rounded-base border border-border bg-card text-card-foreground",
        "shadow-figma-xs hover:shadow-figma-md transition-shadow duration-300",
        className,
      )}
    >
      {/* Top accent ribbon — 4px, solid, persona color */}
      <div className={cn("h-1 w-full", accent)} />

      <div className="flex flex-1 flex-col px-6 pt-6 pb-6">
        {/* Avatar row */}
        <div className="flex items-center justify-between">
          <div className="relative">
            {/* Soft halo */}
            <div className={cn("absolute -inset-2 rounded-2xl", halo)} aria-hidden />
            <div
              className={cn(
                "relative grid h-14 w-14 place-items-center rounded-xl font-display text-[22px] font-bold",
                avatar,
              )}
            >
              {persona.initial}
            </div>
          </div>

          {/* Live + clip pills, top-right */}
          <div className="flex flex-col items-end gap-1.5">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 ring-1 ring-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-500/30">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
                <span className="relative h-1.5 w-1.5 rounded-full bg-emerald-500" />
              </span>
              Live
            </span>
            {showClipHint && (
              <button
                type="button"
                aria-label={`Watch a 30-second clip of ${persona.name}`}
                className="inline-flex items-center gap-1 rounded-full border border-border bg-background px-2 py-0.5 text-[10px] font-medium text-muted-foreground transition hover:text-foreground hover:border-primary/30"
              >
                <PlayCircle className="h-3 w-3" />
                30-sec clip
              </button>
            )}
          </div>
        </div>

        {/* Name + role */}
        <div className="mt-5">
          <h3 className="font-display text-2xl font-bold tracking-[-0.025em] text-foreground">
            {persona.name}
          </h3>
          <span
            className={cn(
              "mt-2 inline-flex rounded-full px-2 py-0.5 text-[10px] uppercase tracking-[0.06em] font-semibold",
              roleBadge,
            )}
          >
            {persona.role}
          </span>
        </div>

        {/* Tagline */}
        <p className="mt-4 text-[15px] leading-[1.55] text-muted-foreground">
          {persona.tagline}
        </p>

        {/* Evaluates list */}
        <ul className="mt-5 space-y-2.5 border-t border-border pt-5">
          {persona.evaluates.map((e) => (
            <li key={e} className="flex items-start gap-2.5 text-sm text-foreground/85">
              <span className="mt-0.5 grid h-4 w-4 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
                <Check className="h-3 w-3" strokeWidth={3} />
              </span>
              <span className="leading-snug">{e}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Bottom accent that lights up on hover */}
      <div
        className={cn(
          "absolute inset-x-0 bottom-0 h-[2px] origin-left scale-x-0 transition-transform duration-500 ease-out",
          accent,
          "group-hover:scale-x-100",
        )}
      />
    </motion.article>
  );
}
