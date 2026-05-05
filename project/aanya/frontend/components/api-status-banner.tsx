/**
 * @fileoverview Tiny "API offline" pill that sits inline above the page title.
 * Used to surface the fact that the backend is unreachable while still letting
 * the UI render via mock fallbacks. Subtle by default — no full-width banner.
 */
"use client";

import { Wifi, WifiOff } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ApiStatusBannerProps {
  /** Show only when the backend is unreachable. */
  show: boolean;
  className?: string;
  /** Override the user-facing message (optional). */
  message?: string;
  /** "pill" (default) shows an inline pill; "bar" shows a thin top bar. */
  variant?: "pill" | "bar";
}

export function ApiStatusBanner({
  show,
  className,
  message = "Backend offline — showing sample data",
  variant = "pill",
}: ApiStatusBannerProps) {
  if (!show) return null;

  if (variant === "bar") {
    return (
      <div
        role="status"
        className={cn(
          "flex items-center gap-2 rounded-md border border-amber-300/60 bg-amber-50/70 px-3 py-1.5 text-xs text-amber-900",
          "dark:border-amber-800/60 dark:bg-amber-950/30 dark:text-amber-200",
          className,
        )}
      >
        <WifiOff className="h-3.5 w-3.5 shrink-0" />
        <span>{message}</span>
      </div>
    );
  }

  return (
    <span
      role="status"
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border border-amber-400/40 bg-amber-100/60 px-2.5 py-0.5 text-[11px] font-medium text-amber-800",
        "dark:border-amber-500/30 dark:bg-amber-950/40 dark:text-amber-200",
        className,
      )}
      title={message}
    >
      <span className="relative flex h-1.5 w-1.5">
        <span className="absolute inset-0 rounded-full bg-amber-500 brand-ping" />
        <span className="relative h-1.5 w-1.5 rounded-full bg-amber-500" />
      </span>
      {message}
    </span>
  );
}

/** Convenience export for components that want the icon name. */
export const ConnectedIcon = Wifi;
export const DisconnectedIcon = WifiOff;
