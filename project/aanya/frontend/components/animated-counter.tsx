/**
 * @fileoverview Counts a number from 0 (or `from`) up to `value` on mount,
 * using framer-motion's spring. Honours `prefers-reduced-motion` by jumping
 * straight to the target.
 */
"use client";

import * as React from "react";
import { motion, useMotionValue, useTransform, animate, useReducedMotion } from "framer-motion";

interface AnimatedCounterProps {
  value: number;
  from?: number;
  durationMs?: number;
  className?: string;
  /** Number of decimal places to render. Defaults to 0. */
  decimals?: number;
  /** Optional suffix (e.g. "%", "d"). */
  suffix?: string;
}

export function AnimatedCounter({
  value,
  from = 0,
  durationMs = 1100,
  className,
  decimals = 0,
  suffix,
}: AnimatedCounterProps) {
  const reduce = useReducedMotion();
  const motionValue = useMotionValue(reduce ? value : from);
  const rounded = useTransform(motionValue, (v) =>
    decimals === 0 ? Math.round(v).toString() : v.toFixed(decimals),
  );

  React.useEffect(() => {
    if (reduce) {
      motionValue.set(value);
      return;
    }
    const controls = animate(motionValue, value, {
      duration: durationMs / 1000,
      ease: [0.22, 1, 0.36, 1],
    });
    return () => controls.stop();
  }, [value, durationMs, motionValue, reduce]);

  return (
    <span className={className}>
      <motion.span>{rounded}</motion.span>
      {suffix}
    </span>
  );
}
