/**
 * @fileoverview Compact dashboard topbar — search in the centre, notifications
 * + theme toggle on the right. Sticks to the top of the main scroll area.
 */
"use client";

import { Bell, Search, Command } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";

export function AppTopbar({ title }: { title?: string }) {
  return (
    <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b bg-background/70 px-4 md:px-6 backdrop-blur">
      <div className="flex-1 min-w-0">
        {title && (
          <h1 className="text-sm font-semibold tracking-tight truncate">
            {title}
          </h1>
        )}
      </div>

      <div className="hidden lg:flex items-center w-80">
        <label className="relative w-full">
          <Search
            className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground pointer-events-none"
            aria-hidden
          />
          <input
            type="search"
            placeholder="Search candidates, jobs, agents…"
            aria-label="Search"
            className="h-8 w-full rounded-md border border-border/70 bg-muted/50 pl-8 pr-14 text-xs placeholder:text-muted-foreground focus:bg-card focus:border-ring/40 focus:outline-none transition-colors"
          />
          <kbd className="absolute right-2 top-1/2 -translate-y-1/2 inline-flex items-center gap-0.5 rounded border border-border bg-card px-1 py-0.5 text-[9px] font-mono text-muted-foreground">
            <Command className="h-2.5 w-2.5" />K
          </kbd>
        </label>
      </div>

      <Button variant="ghost" size="icon" aria-label="Notifications" className="h-8 w-8">
        <Bell className="h-3.5 w-3.5" />
      </Button>
      <div className="md:hidden">
        <ThemeToggle />
      </div>
    </header>
  );
}
