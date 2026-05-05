/**
 * @fileoverview Tiny inline-SVG sparkline. No external chart lib. Renders a
 * smoothed polyline + a soft area fill, plus an optional final-point marker.
 * Designed to live inside metric cards (Linear-style dense dashboards).
 */
import * as React from "react";
import { cn } from "@/lib/utils";

interface SparklineProps {
  data: number[];
  width?: number;
  height?: number;
  /** "up" tints the line indigo (positive trend), "down" tints it coral. */
  trend?: "up" | "down" | "neutral";
  className?: string;
  /** If true, paints a soft gradient area under the line. */
  fill?: boolean;
  /** Show a small dot on the last point. */
  showLastDot?: boolean;
}

export function Sparkline({
  data,
  width = 96,
  height = 28,
  trend = "up",
  className,
  fill = true,
  showLastDot = true,
}: SparklineProps) {
  const id = React.useId();
  const gradId = `spark-grad-${id}`;

  if (!data || data.length === 0) return null;

  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const stepX = data.length > 1 ? width / (data.length - 1) : 0;
  const padY = 3;

  const points = data.map((d, i) => {
    const x = i * stepX;
    const y = height - padY - ((d - min) / range) * (height - padY * 2);
    return [x, y] as const;
  });

  // Catmull-Rom-ish smoothing (cheap version): use simple cubic between points.
  const path = points.reduce((acc, [x, y], i) => {
    if (i === 0) return `M ${x.toFixed(2)} ${y.toFixed(2)}`;
    const [px, py] = points[i - 1];
    const cx = (px + x) / 2;
    return `${acc} Q ${cx.toFixed(2)} ${py.toFixed(2)}, ${x.toFixed(2)} ${y.toFixed(2)}`;
  }, "");

  const areaPath = `${path} L ${(points[points.length - 1][0]).toFixed(2)} ${height} L 0 ${height} Z`;

  const stroke =
    trend === "down"
      ? "hsl(var(--accent))"
      : trend === "neutral"
      ? "hsl(var(--muted-foreground) / 0.6)"
      : "hsl(var(--primary))";

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="Sparkline trend"
      className={cn("overflow-visible", className)}
    >
      <defs>
        <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={stroke} stopOpacity="0.22" />
          <stop offset="100%" stopColor={stroke} stopOpacity="0" />
        </linearGradient>
      </defs>
      {fill && <path d={areaPath} fill={`url(#${gradId})`} />}
      <path
        d={path}
        fill="none"
        stroke={stroke}
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {showLastDot && (
        <circle
          cx={points[points.length - 1][0]}
          cy={points[points.length - 1][1]}
          r="2.4"
          fill={stroke}
        />
      )}
    </svg>
  );
}
