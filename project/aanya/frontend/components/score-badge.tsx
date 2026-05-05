/**
 * @fileoverview Score badge — small pill that colour-codes a 0-100 score.
 * Tones: ≥80 emerald, 60-79 amber, <60 rose. Hover slightly intensifies the
 * tone (subtle but distinctive). Includes an optional tiny dot indicator.
 */
import { cn } from "@/lib/utils";

interface ScoreBadgeProps {
  score: number;
  /** When true, prefixes a tiny dot — useful in tables. */
  withDot?: boolean;
  /** Display "/100" suffix. */
  suffix?: boolean;
  className?: string;
}

export function ScoreBadge({
  score,
  withDot = false,
  suffix = false,
  className,
}: ScoreBadgeProps) {
  const tone =
    score >= 80
      ? "bg-emerald-100 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-900/30 dark:text-emerald-300 dark:ring-emerald-400/20 hover:bg-emerald-200/70 dark:hover:bg-emerald-900/50"
      : score >= 60
      ? "bg-amber-100 text-amber-700 ring-amber-600/20 dark:bg-amber-900/30 dark:text-amber-300 dark:ring-amber-400/20 hover:bg-amber-200/70 dark:hover:bg-amber-900/50"
      : "bg-rose-100 text-rose-700 ring-rose-600/20 dark:bg-rose-900/30 dark:text-rose-300 dark:ring-rose-400/20 hover:bg-rose-200/70 dark:hover:bg-rose-900/50";

  const dotTone =
    score >= 80
      ? "bg-emerald-500"
      : score >= 60
      ? "bg-amber-500"
      : "bg-rose-500";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-semibold",
        "ring-1 ring-inset tabular-nums transition-colors duration-200",
        tone,
        className,
      )}
      aria-label={`Score ${score} out of 100`}
    >
      {withDot && <span className={cn("h-1.5 w-1.5 rounded-full", dotTone)} />}
      {score}
      {suffix && <span className="opacity-60">/100</span>}
    </span>
  );
}
