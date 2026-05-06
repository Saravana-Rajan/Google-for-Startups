/**
 * @fileoverview App sidebar — distinctive collapsible icon-rail (240px expanded,
 * 64px collapsed) inspired by Linear & Cron. Brand mark sits at the top, nav
 * items below with active state showing a 3px coral accent bar on the left.
 * Theme toggle + user avatar live in the footer.
 *
 * Auth integration:
 *   - Footer reads the signed-in user from cookies (lib/auth) instead of the
 *     old hard-coded "Ravi Menon / Karthik Iyer" strings.
 *   - Footer also shows a small sign-out icon button.
 *
 * Candidate flow gating:
 *   - On the portal surface, only the candidate's CURRENT round + already
 *     completed rounds are clickable. Future rounds render with a Lock icon
 *     and a tooltip explaining the recruiter will unlock when ready. The
 *     active round shows a pulsing indigo dot + "Take this round now" hint.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Briefcase,
  Users,
  Boxes,
  ListChecks,
  FileText,
  Code2,
  CircleUserRound,
  PanelLeftClose,
  PanelLeftOpen,
  Sun,
  Moon,
  Bot,
  BarChart3,
  Settings,
  Lock,
  LogOut,
  Video,
} from "lucide-react";
import { useTheme } from "next-themes";
import { motion, AnimatePresence } from "framer-motion";
import { cn } from "@/lib/utils";
import { HMark } from "@/components/h-mark";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import {
  getCurrentUserClient,
  signOut,
  type AuthUser,
} from "@/lib/auth";
import {
  currentCandidate,
  PIPELINE_STAGES,
  type PipelineStage,
} from "@/lib/mock-data";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  /** When set, displayed as a small pill on the right (count or "new"). */
  hint?: string;
  /**
   * For candidate portal items, the pipeline stage this nav row represents.
   * Undefined means "always visible" (e.g. the My Application home link or
   * the Documents page). When set, the row is gated by the candidate's
   * current_round in mock data.
   */
  stage?: PipelineStage;
}

const dashboardNav: NavItem[] = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/jobs", label: "Jobs", icon: Briefcase, hint: "7" },
  { href: "/dashboard/candidates", label: "Candidates", icon: Users, hint: "107" },
  { href: "/dashboard/assets", label: "Assets", icon: Boxes },
  { href: "/dashboard/agents", label: "Agents", icon: Bot, hint: "15" },
  { href: "/dashboard/insights", label: "Insights", icon: BarChart3 },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

const portalNav: NavItem[] = [
  { href: "/portal", label: "My Application", icon: ListChecks },
  { href: "/portal/round/mcq", label: "MCQ Test", icon: FileText, stage: "MCQ" },
  { href: "/portal/round/coding", label: "Coding Test", icon: Code2, stage: "Coding" },
  // Tech Interview — Round 3 with the Arjun avatar agent. Mapped to the
  // Tech1 pipeline stage so the same gating logic that unlocks MCQ/Coding
  // unlocks this row when the candidate reaches Tech1.
  {
    href: "/portal/round/tech-interview",
    label: "Tech Interview",
    icon: Video,
    stage: "Tech1",
  },
  { href: "/portal/documents", label: "Documents", icon: CircleUserRound },
];

interface AppSidebarProps {
  surface: "dashboard" | "portal";
}

export function AppSidebar({ surface }: AppSidebarProps) {
  const pathname = usePathname();
  const items = surface === "dashboard" ? dashboardNav : portalNav;
  const surfaceLabel = surface === "dashboard" ? "Recruiter" : "Candidate";

  // Persist collapsed state in localStorage
  const [collapsed, setCollapsed] = React.useState(false);
  const [mounted, setMounted] = React.useState(false);
  const [user, setUser] = React.useState<AuthUser | null>(null);

  React.useEffect(() => {
    setMounted(true);
    const stored = window.localStorage.getItem("hj-sidebar-collapsed");
    if (stored === "1") setCollapsed(true);
    setUser(getCurrentUserClient());
  }, []);

  // Fall back to surface-specific demo identity until cookies are read,
  // so the first paint isn't blank. After hydration the real user replaces it.
  const displayName =
    user?.name ?? (surface === "dashboard" ? "Ravi Menon" : "Karthik Iyer");
  const displayRole =
    user?.role === "recruiter"
      ? "Talent Lead"
      : user?.role === "candidate"
        ? "Candidate"
        : surface === "dashboard"
          ? "Talent Lead"
          : "Candidate";
  const userInitials = computeInitials(displayName);

  // Candidate gating — figure out which stage they're on and which nav rows
  // should be locked. Anything before currentStage is "completed", anything
  // after is "locked future".
  const candidateStageIdx = PIPELINE_STAGES.indexOf(currentCandidate.currentStage);

  const toggle = () => {
    setCollapsed((prev) => {
      const next = !prev;
      window.localStorage.setItem("hj-sidebar-collapsed", next ? "1" : "0");
      return next;
    });
  };

  const width = collapsed ? 64 : 240;

  return (
    <aside
      style={{ width }}
      className={cn(
        "hidden md:flex shrink-0 flex-col border-r bg-card/40 backdrop-blur-sm",
        "transition-[width] duration-300 ease-out sticky top-0 h-screen",
      )}
      aria-label="Sidebar navigation"
    >
      {/* Brand */}
      <div className={cn("flex items-center h-14 px-3", collapsed ? "justify-center" : "justify-between")}>
        <Link href="/" className="flex items-center gap-2 min-w-0" aria-label="HireJays home">
          <HMark size={28} />
          <AnimatePresence initial={false}>
            {!collapsed && (
              <motion.div
                initial={{ opacity: 0, width: 0 }}
                animate={{ opacity: 1, width: "auto" }}
                exit={{ opacity: 0, width: 0 }}
                transition={{ duration: 0.18 }}
                className="overflow-hidden whitespace-nowrap"
              >
                <div className="font-display text-sm font-bold tracking-tight leading-tight">HireJays</div>
                <div className="text-[10px] text-muted-foreground leading-tight">{surfaceLabel}</div>
              </motion.div>
            )}
          </AnimatePresence>
        </Link>
        {!collapsed && (
          <button
            type="button"
            onClick={toggle}
            className="grid h-7 w-7 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
            aria-label="Collapse sidebar"
          >
            <PanelLeftClose className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      {/* Divider */}
      <div className="mx-3 border-t border-border/70" />

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto py-3 px-2">
        <ul className="space-y-0.5">
          {items.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/dashboard" || item.href === "/portal"
                ? pathname === item.href
                : pathname?.startsWith(item.href);

            // Candidate gating: when a stage is attached, compare against
            // the candidate's current pipeline position.
            let locked = false;
            let isCurrentStage = false;
            if (surface === "portal" && item.stage) {
              const stageIdx = PIPELINE_STAGES.indexOf(item.stage);
              isCurrentStage = stageIdx === candidateStageIdx;
              locked = stageIdx > candidateStageIdx;
            }

            const linkClasses = cn(
              "group relative flex items-center gap-3 rounded-md px-2.5 py-2 text-sm transition-colors",
              active && !locked
                ? "bg-primary/10 text-primary font-medium"
                : "text-muted-foreground hover:bg-muted/70 hover:text-foreground",
              locked && "opacity-60 cursor-not-allowed hover:bg-transparent hover:text-muted-foreground",
              isCurrentStage && !active && "text-foreground",
              collapsed && "justify-center px-0",
            );

            const linkInner = (
              <>
                {/* Coral accent bar when active */}
                {active && !locked && (
                  <motion.span
                    layoutId={`sidebar-accent-${surface}`}
                    transition={{ type: "spring", stiffness: 350, damping: 30 }}
                    className="absolute left-0 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-full bg-accent"
                  />
                )}
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && (
                  <>
                    <span className="truncate">{item.label}</span>
                    {/* Right-side badge: locked icon, "Now" pulse, or hint pill */}
                    {locked ? (
                      <Lock
                        className="ml-auto h-3 w-3 text-muted-foreground"
                        aria-label="Locked"
                      />
                    ) : isCurrentStage ? (
                      <span className="relative ml-auto inline-flex h-2 w-2 shrink-0" aria-hidden>
                        <span className="absolute inline-flex h-full w-full rounded-full bg-primary opacity-60 animate-ping" />
                        <span className="relative inline-flex h-2 w-2 rounded-full bg-primary" />
                      </span>
                    ) : item.hint ? (
                      <span
                        className={cn(
                          "ml-auto rounded-md px-1.5 py-0.5 text-[10px] font-mono tabular-nums",
                          active
                            ? "bg-primary/15 text-primary"
                            : "bg-muted text-muted-foreground",
                        )}
                      >
                        {item.hint}
                      </span>
                    ) : null}
                  </>
                )}
              </>
            );

            // Locked rows render as a focusable button (so the tooltip can
            // open on keyboard focus + screen readers can announce them) but
            // do nothing on click and announce aria-disabled.
            const linkNode = locked ? (
              <button
                type="button"
                aria-disabled="true"
                aria-label={`${item.label} — locked`}
                tabIndex={0}
                onClick={(e) => e.preventDefault()}
                className={cn(linkClasses, "w-full text-left")}
              >
                {linkInner}
              </button>
            ) : (
              <Link
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={linkClasses}
              >
                {linkInner}
              </Link>
            );

            // Always wrap candidate items with a tooltip explaining the
            // gate. Collapsed sidebars also get the standard label tooltip.
            const tooltipText = locked
              ? "Locked — your recruiter will unlock this when ready."
              : isCurrentStage
                ? `${item.label} — take this round now`
                : item.label;

            return (
              <li key={item.href}>
                {collapsed || locked || isCurrentStage ? (
                  <Tooltip>
                    <TooltipTrigger asChild>{linkNode}</TooltipTrigger>
                    <TooltipContent side="right" sideOffset={8}>
                      {tooltipText}
                    </TooltipContent>
                  </Tooltip>
                ) : (
                  linkNode
                )}
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Divider */}
      <div className="mx-3 border-t border-border/70" />

      {/* Footer: theme toggle + user + sign-out */}
      <div className={cn("flex items-center gap-2 p-2", collapsed && "flex-col")}>
        <ThemeButton mounted={mounted} compact={collapsed} />
        <div
          className={cn(
            "flex items-center gap-2 min-w-0 rounded-md px-2 py-1.5",
            !collapsed && "flex-1 hover:bg-muted/60 transition-colors",
          )}
        >
          <div className="grid h-7 w-7 place-items-center rounded-full bg-gradient-to-br from-primary to-accent text-white text-[10px] font-bold shrink-0 ring-2 ring-background">
            {userInitials}
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <div className="text-xs font-medium truncate leading-tight">{displayName}</div>
              <div className="text-[10px] text-muted-foreground truncate leading-tight">{displayRole}</div>
            </div>
          )}
        </div>

        {!collapsed && (
          <Tooltip>
            <TooltipTrigger asChild>
              <button
                type="button"
                onClick={signOut}
                className="grid h-7 w-7 shrink-0 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                aria-label="Sign out"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </TooltipTrigger>
            <TooltipContent side="top">Sign out</TooltipContent>
          </Tooltip>
        )}

        {collapsed && (
          <>
            <Tooltip>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  onClick={signOut}
                  className="grid h-7 w-7 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                  aria-label="Sign out"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </TooltipTrigger>
              <TooltipContent side="right" sideOffset={8}>
                Sign out
              </TooltipContent>
            </Tooltip>
            <button
              type="button"
              onClick={toggle}
              className="grid h-7 w-7 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
              aria-label="Expand sidebar"
            >
              <PanelLeftOpen className="h-3.5 w-3.5" />
            </button>
          </>
        )}
      </div>
    </aside>
  );
}

function ThemeButton({ mounted, compact }: { mounted: boolean; compact: boolean }) {
  const { theme, setTheme, resolvedTheme } = useTheme();
  if (!mounted) {
    return <span className={cn("grid h-7 w-7 place-items-center rounded-md", compact ? "" : "")} />;
  }
  const isDark = (resolvedTheme ?? theme) === "dark";
  return (
    <button
      type="button"
      onClick={() => setTheme(isDark ? "light" : "dark")}
      className="grid h-7 w-7 shrink-0 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
      aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
    >
      {isDark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
    </button>
  );
}

/** Two-letter initials from a "First Last" name; falls back to "??" gracefully. */
function computeInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "??";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}
