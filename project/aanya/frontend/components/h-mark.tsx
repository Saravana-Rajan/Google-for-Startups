/**
 * @fileoverview HireJays brand mark — a 2×4 grid of bold right-pointing
 * chevrons in brand indigo. Reads as motion / fast-forward / automation,
 * which mirrors the "hire in 18 days, not 60" speed message. Renders at
 * any size; pairs with the wordmark in the nav and footer. No external
 * assets — pure inline SVG.
 */
import * as React from "react";
import { cn } from "@/lib/utils";

interface HMarkProps {
  className?: string;
  /** Side length in pixels (defaults to 28). The mark is rendered with a
   *  square viewBox so width === height. */
  size?: number;
  /** Render with a soft outer glow — useful on dark backgrounds. */
  glow?: boolean;
  /** Decorative only? Defaults to true. */
  decorative?: boolean;
  /** Override the chevron color. Defaults to the brand indigo (#1447e6). */
  color?: string;
}

/**
 * Single right-pointing chevron path. Drawn inside a 28×28 cell so 4 chevrons
 * fit horizontally in the 100-unit viewBox with 2 units of inner padding and
 * a small horizontal overlap that creates the "swarm" rhythm in the original
 * artwork.
 */
const CHEVRON_PATH =
  "M0 0 L14 11 L0 22 L4 11 Z";

interface ChevronCell {
  x: number;
  y: number;
}

const CHEVRON_CELLS: ChevronCell[] = [
  // Row 1
  { x: 0, y: 0 },
  { x: 18, y: 0 },
  { x: 36, y: 0 },
  { x: 54, y: 0 },
  // Row 2
  { x: 0, y: 26 },
  { x: 18, y: 26 },
  { x: 36, y: 26 },
  { x: 54, y: 26 },
];

export function HMark({
  className,
  size = 28,
  glow = false,
  decorative = true,
  color = "#1447e6",
}: HMarkProps) {
  const id = React.useId();
  const blurId = `hmark-blur-${id}`;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 72 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role={decorative ? "presentation" : "img"}
      aria-hidden={decorative}
      aria-label={decorative ? undefined : "HireJays"}
      className={cn("shrink-0", className)}
    >
      {glow && (
        <defs>
          <filter id={blurId} x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="2" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
      )}
      <g
        fill={color}
        filter={glow ? `url(#${blurId})` : undefined}
      >
        {CHEVRON_CELLS.map((cell, i) => (
          <path
            key={i}
            d={CHEVRON_PATH}
            transform={`translate(${cell.x} ${cell.y})`}
          />
        ))}
      </g>
    </svg>
  );
}
