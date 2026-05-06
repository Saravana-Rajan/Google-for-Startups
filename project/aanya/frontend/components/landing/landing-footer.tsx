/**
 * @fileoverview Multi-column footer for the landing page. Four content
 * columns (Product / Company / Resources / Legal), brand mark + tagline on
 * the left, social links + built-with credit + copyright underneath. Quiet
 * hierarchy so it doesn't fight with the CTA section above it.
 */
"use client";

import Link from "next/link";
import { Github, Twitter, Linkedin, Mail } from "lucide-react";
import { HMark } from "@/components/h-mark";

const COLUMNS = [
  {
    heading: "Product",
    links: [
      { label: "Recruiter dashboard", href: "/dashboard" },
      { label: "Candidate portal", href: "/portal" },
      { label: "Interviewers", href: "#agents" },
      { label: "Pricing", href: "#" },
    ],
  },
  {
    heading: "Company",
    links: [
      { label: "About", href: "#" },
      { label: "Founder note", href: "#cta" },
      { label: "Careers", href: "#" },
      { label: "Press kit", href: "#" },
    ],
  },
  {
    heading: "Resources",
    links: [
      { label: "How it works", href: "#how" },
      { label: "FAQ", href: "#faq" },
      { label: "Changelog", href: "#" },
      { label: "Status", href: "#" },
    ],
  },
  {
    heading: "Legal",
    links: [
      { label: "Privacy", href: "#" },
      { label: "Terms", href: "#" },
      { label: "DPDP compliance", href: "#" },
      { label: "Contact", href: "#" },
    ],
  },
];

export function LandingFooter() {
  return (
    <footer className="relative overflow-hidden border-t border-border bg-background">
      <div className="container py-12 md:py-14 lg:py-16">
        <div className="mx-auto max-w-7xl">
          <div className="grid grid-cols-1 lg:grid-cols-[1.4fr_3fr] gap-10 md:gap-12">
            {/* Brand block */}
            <div>
              <Link href="/" className="inline-flex items-center gap-2.5">
                <HMark size={32} />
                <span className="font-display text-lg font-bold tracking-[-0.02em] text-foreground">
                  HireJays
                </span>
              </Link>
              <p className="mt-4 max-w-xs text-sm leading-[1.55] text-muted-foreground">
                Autonomous AI hiring &amp; onboarding. Built India-first on Google
                ADK, Gemini and Cloud Run.
              </p>
              <div className="mt-6 flex items-center gap-2">
                {[
                  { Icon: Github, href: "https://github.com", label: "GitHub" },
                  { Icon: Twitter, href: "#", label: "Twitter" },
                  { Icon: Linkedin, href: "#", label: "LinkedIn" },
                  { Icon: Mail, href: "mailto:hello@hirejays.in", label: "Email" },
                ].map((s) => (
                  <a
                    key={s.label}
                    href={s.href}
                    aria-label={s.label}
                    className="grid h-9 w-9 place-items-center rounded-lg border border-border bg-card text-muted-foreground transition-colors hover:border-primary hover:text-primary shadow-figma-xs"
                  >
                    <s.Icon className="h-4 w-4" />
                  </a>
                ))}
              </div>
            </div>

            {/* Link columns — single column on phone, 2 on tablet, 4 on lg+ */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
              {COLUMNS.map((col) => (
                <div key={col.heading}>
                  <div className="text-[11px] uppercase tracking-[0.08em] font-semibold text-foreground">
                    {col.heading}
                  </div>
                  <ul className="mt-4 space-y-3">
                    {col.links.map((l) => (
                      <li key={l.label}>
                        <Link
                          href={l.href}
                          className="text-sm text-muted-foreground transition-colors hover:text-foreground"
                        >
                          {l.label}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>

          {/* Bottom bar */}
          <div className="mt-12 md:mt-14 flex flex-col items-start gap-3 border-t border-border pt-6 text-xs text-muted-foreground md:flex-row md:items-center md:justify-between">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <span>© 2026 HireJays</span>
              <span className="hidden md:inline">·</span>
              <span>Built for the Google for Startups AI Agents Challenge</span>
            </div>
            <div className="flex items-center gap-4">
              <span className="font-mono">v0.1 · demo</span>
              <span>Made in Bengaluru 🇮🇳</span>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
