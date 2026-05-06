/**
 * @fileoverview Quoted testimonial styled card that sits beneath the three
 * persona cards. Visually anchors the persona section with a single big
 * social-proof statement and a star-rating chip. Designed to scan in 1–2
 * seconds without competing with the persona cards above it.
 */
"use client";

import { motion } from "framer-motion";
import { Star, Quote } from "lucide-react";

export function PersonaTestimonial() {
  return (
    <motion.figure
      initial={false}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, delay: 0.2, ease: [0.22, 1, 0.36, 1] }}
      className="relative mx-auto mt-12 md:mt-14 max-w-4xl"
    >
      <div className="relative overflow-hidden rounded-base border border-border bg-card px-6 py-7 shadow-figma-xs md:px-10 md:py-10">
        <Quote
          aria-hidden
          className="absolute -top-2 -left-1 h-24 w-24 text-primary/[0.05]"
          strokeWidth={1.5}
        />
        <div className="relative flex flex-col items-start gap-6 md:flex-row md:items-center md:justify-between">
          <blockquote className="font-display text-xl md:text-2xl lg:text-[26px] font-semibold tracking-[-0.02em] leading-[1.35] text-foreground">
            &ldquo;Candidates rated their interview experience{" "}
            <span className="text-primary">4.8/5</span> — higher than{" "}
            <span className="text-foreground">78%</span> of human-led panels in
            our pilot.&rdquo;
          </blockquote>
          <div className="flex shrink-0 flex-col items-start gap-1 md:items-end">
            <div className="flex items-center gap-0.5">
              {[0, 1, 2, 3, 4].map((i) => (
                <Star
                  key={i}
                  className="h-4 w-4 fill-amber-400 text-amber-400"
                  strokeWidth={1.5}
                />
              ))}
            </div>
            <div className="text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
              Pilot data · n = 312 candidates
            </div>
          </div>
        </div>
      </div>
    </motion.figure>
  );
}
