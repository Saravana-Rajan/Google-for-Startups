/**
 * @fileoverview CTABand — pre-footer "Get a demo" form section. Two-column
 * layout: copy + bullet proof points on the left, a styled form (name,
 * email, company, hires/year, button) on the right. The form is mock — on
 * submit it fires a sonner toast and clears state. Accessible with proper
 * labels, autocomplete attributes and keyboard navigation. Theme-aware.
 */
"use client";

import * as React from "react";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Check, CalendarClock, Sparkles, BadgeIndianRupee } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const HIRES_PER_YEAR = [
  "1–10 hires",
  "11–50 hires",
  "51–200 hires",
  "201–500 hires",
  "500+ hires",
] as const;

const BULLETS = [
  {
    Icon: CalendarClock,
    title: "30-min live demo",
    body: "Walk through the recruiter dashboard with a HireJays specialist.",
  },
  {
    Icon: Sparkles,
    title: "Sample your role-specific tests",
    body: "We generate MCQ + coding tests for one of your live roles, on the call.",
  },
  {
    Icon: BadgeIndianRupee,
    title: "Custom pricing for 50+ hires/yr",
    body: "Volume tiers, annual commits and Indian-org compliance — all transparent.",
  },
];

export function CTABand() {
  const reduce = useReducedMotion();
  const formRef = React.useRef<HTMLFormElement>(null);

  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    toast.success("Thanks! Our team will reach out within 4 hours.", {
      description: "We received your demo request — usually we reply within 4 working hours.",
    });
    formRef.current?.reset();
  }

  return (
    <section
      id="get-demo"
      aria-labelledby="cta-band-heading"
      className="relative overflow-hidden border-b border-border bg-muted/40 dark:bg-muted/20"
    >
      {/* Gentle brand wash — subtle, single source */}
      <div
        aria-hidden
        className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_60%_40%_at_50%_0%,hsl(var(--primary)/0.10),transparent_70%)]"
      />

      <div className="container py-16 md:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <div className="grid grid-cols-1 lg:grid-cols-[1fr_1fr] gap-10 md:gap-12 lg:gap-16 items-start">
            {/* LEFT — copy + proof bullets */}
            <motion.div
              initial={reduce ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            >
              <span className="inline-flex items-center gap-1.5 rounded-full border border-primary/20 bg-primary/[0.06] px-3 py-1 text-[11px] uppercase tracking-[0.08em] font-semibold text-primary">
                Ready to hire smarter?
              </span>
              <h2
                id="cta-band-heading"
                className="font-display mt-5 text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold tracking-[-0.035em] leading-[1.05] text-foreground"
              >
                Talk to a HireJays specialist today.
              </h2>
              <p className="mt-5 text-base md:text-lg text-muted-foreground leading-[1.55] max-w-md">
                Book a 30-minute walkthrough. We&apos;ll generate role-specific
                tests for one of your open jobs live on the call.
              </p>

              <ul className="mt-8 space-y-5">
                {BULLETS.map((b) => (
                  <li key={b.title} className="flex items-start gap-4">
                    <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-primary/10 text-primary">
                      <b.Icon className="h-5 w-5" strokeWidth={2} />
                    </span>
                    <div>
                      <div className="text-[15px] font-semibold text-foreground leading-snug">
                        {b.title}
                      </div>
                      <div className="mt-1 text-[13.5px] text-muted-foreground leading-[1.55]">
                        {b.body}
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </motion.div>

            {/* RIGHT — styled form card */}
            <motion.div
              initial={reduce ? false : { opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
              className="relative"
            >
              <div
                aria-hidden
                className="absolute -inset-4 -z-10 rounded-3xl bg-[radial-gradient(ellipse_70%_60%_at_50%_50%,hsl(var(--primary)/0.10),transparent_70%)] blur-2xl"
              />
              <form
                ref={formRef}
                onSubmit={handleSubmit}
                className="rounded-base border border-border bg-card p-6 md:p-7 shadow-figma-md"
                aria-label="Book a demo"
              >
                <div className="text-[11px] uppercase tracking-[0.08em] font-semibold text-muted-foreground">
                  Book a demo
                </div>
                <div className="font-display mt-1 text-xl md:text-2xl font-bold tracking-[-0.02em] text-foreground">
                  Tell us about your hiring.
                </div>

                <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="sm:col-span-1">
                    <Label htmlFor="cta-name" className="text-xs font-semibold text-foreground">
                      Full name
                    </Label>
                    <Input
                      id="cta-name"
                      name="name"
                      autoComplete="name"
                      placeholder="Priya Sharma"
                      required
                      className="mt-1.5"
                    />
                  </div>
                  <div className="sm:col-span-1">
                    <Label htmlFor="cta-email" className="text-xs font-semibold text-foreground">
                      Work email
                    </Label>
                    <Input
                      id="cta-email"
                      name="email"
                      type="email"
                      autoComplete="email"
                      placeholder="priya@razorpay.com"
                      required
                      className="mt-1.5"
                    />
                  </div>
                  <div className="sm:col-span-1">
                    <Label htmlFor="cta-company" className="text-xs font-semibold text-foreground">
                      Company
                    </Label>
                    <Input
                      id="cta-company"
                      name="company"
                      autoComplete="organization"
                      placeholder="Razorpay"
                      required
                      className="mt-1.5"
                    />
                  </div>
                  <div className="sm:col-span-1">
                    <Label htmlFor="cta-hires" className="text-xs font-semibold text-foreground">
                      Hires per year
                    </Label>
                    {/* Native select keeps the form lightweight and fully accessible.
                        Styled to match the Input primitive. */}
                    <select
                      id="cta-hires"
                      name="hiresPerYear"
                      defaultValue=""
                      required
                      className="mt-1.5 flex h-10 w-full rounded-base border border-[var(--color-border-default-medium)] bg-background px-3 py-2.5 text-sm text-heading shadow-xs transition-colors focus-visible:outline-none focus-visible:border-[var(--color-border-brand)] focus-visible:ring-2 focus-visible:ring-ring/30"
                    >
                      <option value="" disabled>
                        Select volume
                      </option>
                      {HIRES_PER_YEAR.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <Button
                  type="submit"
                  size="lg"
                  className="group mt-6 h-11 w-full gap-2 px-5 text-sm font-semibold rounded-[10px] bg-primary text-primary-foreground hover:bg-[hsl(225,84%,42%)] shadow-figma-sm hover:shadow-figma-md transition-all"
                >
                  Book demo
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
                </Button>

                <div className="mt-4 flex items-center gap-2 text-[11px] text-muted-foreground">
                  <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <span>
                    No credit card. We reply within 4 working hours, IST.
                  </span>
                </div>
              </form>
            </motion.div>
          </div>
        </div>
      </div>
    </section>
  );
}
