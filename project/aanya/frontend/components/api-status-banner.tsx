"use client";

import { AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ApiStatusBannerProps {
  /** Show only when the backend is unreachable. */
  show: boolean;
  className?: string;
  /** Override the user-facing message (optional). */
  message?: string;
}

export function ApiStatusBanner({
  show,
  className,
  message = "Aanya backend is unreachable — showing cached / sample data. Start the API at NEXT_PUBLIC_API_URL to load live records.",
}: ApiStatusBannerProps) {
  if (!show) return null;
  return (
    <div
      role="alert"
      className={cn(
        "flex items-start gap-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/30 dark:text-amber-200",
        className
      )}
    >
      <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
      <span>{message}</span>
    </div>
  );
}
