/**
 * @fileoverview Settings page — placeholder stub. Real settings (team,
 * billing, integrations, agent config) come post-MVP. For now this just
 * shows what's configurable so the sidebar nav doesn't 404.
 */
"use client";

import { Bell, Building2, CreditCard, Key, Plug, Shield, Users } from "lucide-react";
import Link from "next/link";

const SECTIONS = [
  {
    id: "workspace",
    label: "Workspace",
    icon: Building2,
    description: "Company name, logo, default location, currency, timezone.",
    items: ["Company profile", "Default JD template", "Hiring manager roles"],
  },
  {
    id: "team",
    label: "Team & permissions",
    icon: Users,
    description: "Add recruiters, set role-based access, audit logins.",
    items: ["Members (3 active)", "Roles", "Single sign-on (SAML)"],
  },
  {
    id: "agents",
    label: "Agent configuration",
    icon: Plug,
    description: "Tune which agents run, thresholds, escalation rules.",
    items: ["Pass thresholds", "Cheat-detection sensitivity", "Negotiation policy"],
  },
  {
    id: "integrations",
    label: "Integrations",
    icon: Key,
    description: "Connect LinkedIn, Naukri, Gmail, Calendar, HeyGen, Slack, ATS.",
    items: ["12 available", "5 connected"],
  },
  {
    id: "notifications",
    label: "Notifications",
    icon: Bell,
    description: "Email + Slack alerts for shortlists, offers, cheat flags.",
    items: ["Email digest", "Slack channel routing", "On-call schedule"],
  },
  {
    id: "billing",
    label: "Billing",
    icon: CreditCard,
    description: "Per-hire pricing, invoices, GST, payment method.",
    items: ["Plan: Growth · ₹9,000/hire", "Hires this month: 6"],
  },
  {
    id: "security",
    label: "Security & compliance",
    icon: Shield,
    description: "Audit log, data retention, DPDP / GDPR compliance posture.",
    items: ["DPDP-ready", "30-day audit log", "Data residency: asia-south1"],
  },
];

export default function SettingsPage() {
  return (
    <div className="container py-10 md:py-12 max-w-5xl">
      <div className="mb-8">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card px-2.5 py-1 text-[11px] font-semibold tracking-tight text-muted-foreground shadow-figma-xs">
          Workspace
        </span>
        <h1 className="font-display mt-4 text-[34px] md:text-[44px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground">
          Settings
        </h1>
        <p className="mt-3 text-base text-muted-foreground leading-[1.55] max-w-2xl">
          Configure your HireJays workspace, agent behavior, integrations, and team access.
          Most settings are sensible by default — tune only what you need.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {SECTIONS.map((s) => (
          <Link
            key={s.id}
            href="#"
            className="group rounded-xl border border-border bg-card p-5 shadow-figma-xs hover:shadow-figma-sm hover:border-primary/40 transition"
          >
            <div className="flex items-start gap-3">
              <div className="grid h-10 w-10 place-items-center rounded-lg bg-primary/10 text-primary shrink-0">
                <s.icon className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <div className="font-display text-base font-semibold tracking-[-0.01em] text-foreground group-hover:text-primary transition">
                  {s.label}
                </div>
                <p className="mt-1 text-sm text-muted-foreground leading-snug">
                  {s.description}
                </p>
                <ul className="mt-3 flex flex-wrap gap-1.5">
                  {s.items.map((item) => (
                    <li
                      key={item}
                      className="text-[11px] inline-flex items-center rounded-full border border-border bg-secondary-medium/60 px-2 py-0.5 text-muted-foreground"
                    >
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </Link>
        ))}
      </div>

      <div className="mt-10 rounded-xl border border-dashed border-border bg-secondary-medium/40 p-6 text-center">
        <p className="text-sm text-muted-foreground">
          This is the demo build. Detailed configuration UI ships with the production release.
        </p>
      </div>
    </div>
  );
}
