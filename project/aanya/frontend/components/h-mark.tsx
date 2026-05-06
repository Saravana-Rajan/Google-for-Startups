/**
 * @fileoverview HireJays brand mark — a stylized "H" rendered as inline SVG with
 * a brand-gradient fill (indigo → coral). Renderable at any size; pairs with
 * the wordmark when shown in the sidebar / nav. No external assets.
 */
import * as React from "react";
import { cn } from "@/lib/utils";

interface HMarkProps {
  className?: string;
  /** Side length in pixels (defaults to 28). */
  size?: number;
  /** Render with a soft outer glow — useful on dark backgrounds. */
  glow?: boolean;
  /** Decorative only? Defaults to true. */
  decorative?: boolean;
}

export function HMark({ className, size = 28, glow = false, decorative = true }: HMarkProps) {
  const id = React.useId();
  const gradId = `hmark-grad-${id}`;
  const blurId = `hmark-blur-${id}`;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role={decorative ? "presentation" : "img"}
      aria-hidden={decorative}
      aria-label={decorative ? undefined : "HireJays"}
      className={cn("shrink-0", className)}
    >
      <defs>
        {/* Brand gradient — Figma primary/700 (#1447e6) → warm amber accent
            (#fe9a00). The amber is taken from Figma amber/500; it's the
            highest-contrast accent that doesn't fight the deep blue. */}
        <linearGradient id={gradId} x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#1447e6" />
          <stop offset="100%" stopColor="#fe9a00" />
        </linearGradient>
        {glow && (
          <filter id={blurId} x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="2" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        )}
      </defs>
      {/* Rounded square background */}
      <rect
        x="0.75"
        y="0.75"
        width="30.5"
        height="30.5"
        rx="8"
        fill={`url(#${gradId})`}
        filter={glow ? `url(#${blurId})` : undefined}
      />
      {/* Stylized H — two pillars + a sparkline cross-bar that nods to the
          hiring funnel pulse. White on the gradient. */}
      <g stroke="white" strokeWidth="2.5" strokeLinecap="round">
        <line x1="10" y1="9" x2="10" y2="23" />
        <line x1="22" y1="9" x2="22" y2="23" />
        <path d="M10 16 L14 14 L18 18 L22 16" fill="none" strokeWidth="2" />
      </g>
    </svg>
  );
}
