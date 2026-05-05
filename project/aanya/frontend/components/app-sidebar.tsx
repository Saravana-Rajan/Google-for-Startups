"use client";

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
  Sparkles,
  CircleUserRound,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const dashboardNav: NavItem[] = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/jobs", label: "Jobs", icon: Briefcase },
  { href: "/dashboard/candidates", label: "Candidates", icon: Users },
  { href: "/dashboard/assets", label: "Assets", icon: Boxes },
];

const portalNav: NavItem[] = [
  { href: "/portal", label: "My Application", icon: ListChecks },
  { href: "/portal/round/mcq", label: "MCQ Test", icon: FileText },
  { href: "/portal/round/coding", label: "Coding Test", icon: Code2 },
  { href: "/portal/documents", label: "Documents", icon: CircleUserRound },
];

interface AppSidebarProps {
  surface: "dashboard" | "portal";
}

export function AppSidebar({ surface }: AppSidebarProps) {
  const pathname = usePathname();
  const items = surface === "dashboard" ? dashboardNav : portalNav;
  const surfaceLabel = surface === "dashboard" ? "Recruiter" : "Candidate";

  return (
    <aside
      className="hidden md:flex md:w-64 shrink-0 flex-col border-r bg-card/50 backdrop-blur-sm"
      aria-label="Sidebar navigation"
    >
      <div className="flex h-16 items-center gap-2 px-6 border-b">
        <div className="grid h-8 w-8 place-items-center rounded-md bg-primary text-primary-foreground shadow-sm">
          <Sparkles className="h-4 w-4" />
        </div>
        <div>
          <div className="text-sm font-semibold leading-tight">Aanya</div>
          <div className="text-[11px] text-muted-foreground leading-tight">{surfaceLabel} workspace</div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto py-4 px-3">
        <ul className="space-y-1">
          {items.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/dashboard" || item.href === "/portal"
                ? pathname === item.href
                : pathname?.startsWith(item.href);
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className={cn(
                    "group flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
                    active
                      ? "bg-primary/10 text-primary font-medium"
                      : "text-muted-foreground hover:bg-accent hover:text-foreground"
                  )}
                  aria-current={active ? "page" : undefined}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className="border-t p-4">
        <div className="flex items-center gap-2 rounded-md bg-muted/40 px-3 py-2">
          <div className="grid h-8 w-8 place-items-center rounded-full bg-primary/15 text-primary text-xs font-semibold">
            {surface === "dashboard" ? "RM" : "PS"}
          </div>
          <div className="min-w-0">
            <div className="text-xs font-medium truncate">
              {surface === "dashboard" ? "Ravi Menon" : "Priya Sharma"}
            </div>
            <div className="text-[11px] text-muted-foreground truncate">
              {surface === "dashboard" ? "Talent Lead" : "Candidate"}
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
