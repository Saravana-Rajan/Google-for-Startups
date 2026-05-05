/**
 * @fileoverview Persona card — displays one of the three named AI interviewers
 * (Arjun, Vikram, Ananya) on the landing page. Stylized gradient header with a
 * large initial badge, name, role tagline and a short list of "what I evaluate"
 * bullets. Lifts on hover. All in pure Tailwind + framer-motion.
 */
"use client";

import { motion } from "framer-motion";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";
import type { InterviewerPersona } from "@/lib/mock-data";

interface PersonaCardProps {
  persona: InterviewerPersona;
  /** Used by parent stagger; passed through to motion.div. */
  index?: number;
  className?: string;
}

export function PersonaCard({ persona, index = 0, className }: PersonaCardProps) {
  return (
    <motion.article
      initial={{ opacity: 0, y: 16 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.55, delay: index * 0.08, ease: [0.22, 1, 0.36, 1] }}
      whileHover={{ y: -6 }}
      className={cn(
        "group relative overflow-hidden rounded-2xl border bg-card text-card-foreground shadow-soft",
        "transition-shadow duration-300 hover:shadow-floating",
        className,
      )}
    >
      {/* Gradient header */}
      <div
        className={cn(
          "relative h-28 bg-gradient-to-br",
          persona.gradientFrom,
          persona.gradientTo,
        )}
      >
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(255,255,255,0.35),transparent_60%)]" />
        <div className="absolute inset-0 bg-dots opacity-[0.08]" />
        {/* Avatar */}
        <div
          className={cn(
            "absolute -bottom-9 left-6 grid h-[72px] w-[72px] place-items-center rounded-2xl",
            "bg-card text-foreground ring-4 ring-card",
            "shadow-elevated",
          )}
        >
          <div
            className={cn(
              "grid h-[60px] w-[60px] place-items-center rounded-xl bg-gradient-to-br text-white text-2xl font-display font-bold",
              persona.gradientFrom,
              persona.gradientTo,
            )}
          >
            {persona.initial}
          </div>
        </div>
        {/* Live dot */}
        <div className="absolute top-3 right-3 flex items-center gap-1.5 rounded-full bg-black/25 px-2 py-1 text-[10px] font-medium text-white backdrop-blur">
          <span className="relative flex h-1.5 w-1.5">
            <span className="absolute inset-0 rounded-full bg-emerald-300 brand-ping" />
            <span className="relative h-1.5 w-1.5 rounded-full bg-emerald-300" />
          </span>
          Live
        </div>
      </div>

      <div className="px-6 pt-12 pb-6">
        <h3 className="font-display text-xl font-bold tracking-tight">
          {persona.name}
        </h3>
        <p className="text-xs uppercase tracking-wider font-semibold text-muted-foreground mt-0.5">
          {persona.role}
        </p>
        <p className="mt-3 text-sm leading-relaxed text-foreground/80">
          {persona.tagline}
        </p>
        <ul className="mt-4 space-y-2">
          {persona.evaluates.map((e) => (
            <li key={e} className="flex items-start gap-2 text-sm text-foreground/80">
              <span className="mt-0.5 grid h-4 w-4 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
                <Check className="h-3 w-3" strokeWidth={3} />
              </span>
              <span>{e}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Bottom accent that lights up on hover */}
      <div
        className={cn(
          "absolute inset-x-0 bottom-0 h-[3px] origin-left scale-x-0 transition-transform duration-500 ease-out",
          "bg-gradient-to-r",
          persona.gradientFrom,
          persona.gradientTo,
          "group-hover:scale-x-100",
        )}
      />
    </motion.article>
  );
}
