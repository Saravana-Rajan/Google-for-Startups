/**
 * @fileoverview "Built on / Powered by" trust strip. Renders the platform
 * dependencies as small pill-style badges in a subtly-marquee'd row. Names
 * are typeset (no third-party logo files needed) so the strip stays sharp at
 * any DPR and works in dark mode without inverted SVG hacks.
 */
"use client";

import { motion, useReducedMotion } from "framer-motion";
import { cn } from "@/lib/utils";

interface BuiltOnLogo {
  name: string;
  /** Optional subtle hint shown smaller next to the name. */
  tag?: string;
  /** Optional emoji prefix (e.g. flag for Naukri). */
  prefix?: string;
}

const LOGOS: BuiltOnLogo[] = [
  { name: "Google ADK" },
  { name: "Gemini" },
  { name: "Vertex AI" },
  { name: "Cloud Run" },
  { name: "Firestore" },
  { name: "Naukri", prefix: "🇮🇳" },
  { name: "LinkedIn" },
  { name: "HeyGen" },
];

export function BuiltOnStrip() {
  const reduce = useReducedMotion();
  // Duplicate the row so we can loop seamlessly
  const row = [...LOGOS, ...LOGOS];

  return (
    <section
      aria-label="Technologies HireJays is built on"
      className="relative border-y border-border bg-[hsl(220,14%,96%)]/40 dark:bg-muted/30"
    >
      <div className="container py-10">
        <div className="text-center">
          <span className="inline-block text-[10px] uppercase tracking-[0.18em] font-semibold text-muted-foreground">
            Built on · Powered by
          </span>
        </div>

        {/* Marquee — gradient-faded edges. Chips now use Figma badge style:
            crisp white background, 1px border, no blur, tighter padding. */}
        <div className="relative mt-5 overflow-hidden [mask-image:linear-gradient(to_right,transparent,black_8%,black_92%,transparent)]">
          <motion.div
            className="flex w-max items-center gap-2.5"
            animate={reduce ? undefined : { x: ["0%", "-50%"] }}
            transition={{ duration: 32, repeat: Infinity, ease: "linear" }}
          >
            {row.map((logo, i) => (
              <span
                key={`${logo.name}-${i}`}
                className={cn(
                  "inline-flex shrink-0 items-center gap-1.5 rounded-full",
                  "border border-border bg-background px-3 py-1.5",
                  "text-[13px] font-semibold tracking-[-0.005em] text-foreground/80",
                  "shadow-figma-xs",
                  "hover:text-foreground hover:border-primary/30 transition-colors",
                )}
              >
                {logo.prefix && <span className="text-[13px]">{logo.prefix}</span>}
                <span>{logo.name}</span>
                {logo.tag && (
                  <span className="text-[10px] font-mono text-muted-foreground">
                    {logo.tag}
                  </span>
                )}
              </span>
            ))}
          </motion.div>
        </div>
      </div>
    </section>
  );
}
