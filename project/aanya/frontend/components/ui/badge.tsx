/**
 * @fileoverview Badge primitive — matches Figma node 1146:7726. Uses
 * rounded-full pills with the brand-soft / brand-softer Figma fills for the
 * brand variant, semantic palettes for success/warning/info/destructive
 * (sourced from Figma green/700, amber, sky, rose ramps), and the
 * tracking-tight 12px text size.
 */
import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium leading-4 tracking-tight transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2",
  {
    variants: {
      variant: {
        // Default = brand pill (Figma bg-brand-softer + fg-brand-strong + border-brand-subtle)
        default:
          "border-[var(--color-border-brand-subtle)] bg-[var(--color-bg-brand-softer)] text-fg-brand-strong",
        secondary:
          "border-[var(--color-border-default)] bg-[var(--color-bg-neutral-tertiary)] text-heading",
        destructive:
          "border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300",
        outline:
          "border-[var(--color-border-default)] bg-transparent text-heading",
        success:
          "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300",
        warning:
          "border-[var(--color-border-warning-subtle)] bg-[var(--color-bg-warning-soft)] text-fg-warning",
        info:
          "border-sky-200 bg-sky-50 text-sky-700 dark:border-sky-900/60 dark:bg-sky-950/40 dark:text-sky-300",
      },
    },
    defaultVariants: { variant: "default" },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
