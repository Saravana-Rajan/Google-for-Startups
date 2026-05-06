/**
 * @fileoverview BrowserFrame — wraps any product mockup in a stylised browser
 * window (rounded corners, traffic-light dots, fake URL bar). Used to sell
 * dashboard/portal previews on the landing page as if they were screenshots
 * from the running product. Composable: pass children for the page content.
 */
"use client";

import * as React from "react";
import { Lock } from "lucide-react";
import { cn } from "@/lib/utils";

interface BrowserFrameProps {
  url?: string;
  children: React.ReactNode;
  className?: string;
  /** Render with a deeper shadow + ring — for hero/featured mockups. */
  accent?: boolean;
}

export function BrowserFrame({
  url = "app.hirejays.in/dashboard",
  children,
  className,
  accent = false,
}: BrowserFrameProps) {
  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-2xl border border-border bg-card",
        accent
          ? "shadow-figma-md ring-1 ring-border/60"
          : "shadow-figma-sm ring-1 ring-border/40",
        className,
      )}
    >
      {/* Browser chrome — slightly tighter, closer to Figma "card header" */}
      <div className="flex items-center gap-2 border-b border-border bg-muted/40 px-3.5 py-2.5">
        <div className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-rose-400/80" />
          <span className="h-2.5 w-2.5 rounded-full bg-amber-400/80" />
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/80" />
        </div>
        <div className="mx-auto flex max-w-md flex-1 items-center gap-1.5 rounded-md border border-border bg-background px-2 py-1 text-[10px] font-mono text-muted-foreground">
          <Lock className="h-2.5 w-2.5 text-emerald-500" />
          <span className="truncate">{url}</span>
        </div>
        <div className="flex items-center gap-1">
          <span className="h-1 w-3 rounded-sm bg-border" />
          <span className="h-1 w-3 rounded-sm bg-border" />
          <span className="h-1 w-3 rounded-sm bg-border" />
        </div>
      </div>

      {/* Page surface */}
      <div className="relative">{children}</div>
    </div>
  );
}
