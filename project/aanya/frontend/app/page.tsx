import Link from "next/link";
import {
  Sparkles,
  Search,
  Brain,
  Code2,
  MessageSquareHeart,
  ShieldCheck,
  IndianRupee,
  Boxes,
  Mail,
  Calendar,
  ArrowRight,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ThemeToggle } from "@/components/theme-toggle";

const features = [
  {
    icon: Search,
    title: "Autonomous Sourcing",
    description: "Pulls candidates from Naukri, LinkedIn & referrals — ranked by JD fit.",
  },
  {
    icon: Brain,
    title: "Resume Scoring",
    description: "Every resume scored 0–100 against your refined JD in seconds.",
  },
  {
    icon: Code2,
    title: "Coding & MCQ Rounds",
    description: "Auto-generated, auto-graded with cheat detection built in.",
  },
  {
    icon: MessageSquareHeart,
    title: "AI Interviewers",
    description: "Tech-1, Tech-2 and HR rounds run by specialised agents — 24×7.",
  },
  {
    icon: IndianRupee,
    title: "Offer Generation",
    description: "Compensation modelled on market data — offer letters in one click.",
  },
  {
    icon: Boxes,
    title: "Asset Provisioning",
    description: "Reserves laptops, peripherals & accessories the moment offer is accepted.",
  },
  {
    icon: ShieldCheck,
    title: "Document Verification",
    description: "Aadhar, PAN, bank KYC — verified end-to-end before Day 1.",
  },
  {
    icon: Calendar,
    title: "Day-1 Orchestration",
    description: "Calendar invites, Slack access, induction plan — all queued automatically.",
  },
];

const agents = [
  "Sourcer", "Resume Scorer", "MCQ Generator", "Cheat Detector", "Coding Evaluator",
  "Tech Interviewer", "HR Interviewer", "Offer Generator", "Onboarding", "Asset Manager",
  "Bank KYC", "Doc Verifier", "Scheduler", "Notifier", "Aanya (Orchestrator)",
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* Top nav */}
      <header className="sticky top-0 z-40 border-b bg-background/80 backdrop-blur">
        <div className="container flex h-16 items-center justify-between">
          <Link href="/" className="flex items-center gap-2 font-semibold">
            <span className="grid h-8 w-8 place-items-center rounded-md bg-primary text-primary-foreground shadow-sm">
              <Sparkles className="h-4 w-4" />
            </span>
            <span>Aanya</span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-muted-foreground">
            <a href="#features" className="hover:text-foreground transition-colors">Features</a>
            <a href="#agents" className="hover:text-foreground transition-colors">Agents</a>
            <a href="#cta" className="hover:text-foreground transition-colors">Get Started</a>
          </nav>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Button asChild variant="outline" size="sm">
              <Link href="/portal">Candidate Portal</Link>
            </Button>
            <Button asChild size="sm">
              <Link href="/dashboard">Recruiter Login</Link>
            </Button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(60%_60%_at_50%_0%,hsl(var(--primary)/0.18),transparent_70%)]"
        />
        <div className="container py-24 md:py-32 text-center max-w-4xl mx-auto">
          <Badge variant="secondary" className="mb-6 inline-flex gap-1.5">
            <Sparkles className="h-3 w-3" />
            Built for the Google for Startups AI Agents Challenge
          </Badge>
          <h1 className="text-4xl md:text-6xl font-bold tracking-tight leading-[1.05]">
            Your fully autonomous{" "}
            <span className="text-primary">AI hiring team</span>{" "}
            — from sourcing to Day 1.
          </h1>
          <p className="mt-6 text-lg md:text-xl text-muted-foreground leading-relaxed max-w-2xl mx-auto">
            Aanya is 15 specialised agents working in concert: they source, score, screen, interview,
            offer, onboard and provision — so your humans stay focused on the conversations that matter.
          </p>
          <div className="mt-10 flex flex-col sm:flex-row gap-3 justify-center">
            <Button asChild size="lg" className="gap-2">
              <Link href="/dashboard">
                Recruiter Login
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link href="/portal">Candidate Portal</Link>
            </Button>
          </div>
          <p className="mt-6 text-xs text-muted-foreground">
            Trusted by talent teams in Bengaluru · Hyderabad · Pune · Chennai
          </p>
        </div>
      </section>

      {/* Features grid */}
      <section id="features" className="border-t bg-muted/30">
        <div className="container py-20 md:py-24">
          <div className="text-center mb-12 max-w-2xl mx-auto">
            <h2 className="text-3xl md:text-4xl font-bold tracking-tight">
              Every step of hiring — owned by an agent.
            </h2>
            <p className="mt-3 text-muted-foreground">
              No more spreadsheets, no more dropped candidates, no more &quot;sorry, we&apos;ll get back to you.&quot;
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {features.map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="group rounded-xl border bg-card p-5 shadow-sm transition-all hover:shadow-md hover:-translate-y-0.5"
                >
                  <div className="grid h-10 w-10 place-items-center rounded-lg bg-primary/10 text-primary">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 font-semibold">{f.title}</h3>
                  <p className="mt-1 text-sm text-muted-foreground leading-relaxed">{f.description}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Agents strip */}
      <section id="agents" className="border-t">
        <div className="container py-20 md:py-24">
          <div className="text-center max-w-2xl mx-auto mb-10">
            <h2 className="text-3xl md:text-4xl font-bold tracking-tight">15 agents. One mission.</h2>
            <p className="mt-3 text-muted-foreground">
              Each agent is purpose-built — they collaborate, escalate to humans on the edge cases,
              and always leave a paper trail.
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-2">
            {agents.map((a) => (
              <Badge key={a} variant="outline" className="text-sm py-1.5 px-3">
                {a}
              </Badge>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section id="cta" className="border-t bg-primary/[0.04]">
        <div className="container py-20 text-center max-w-3xl mx-auto">
          <h2 className="text-3xl md:text-4xl font-bold tracking-tight">
            Ready to fill your next role in 18 days, not 60?
          </h2>
          <p className="mt-3 text-muted-foreground">
            Spin up Aanya for your team in minutes. Bring your own ATS or use ours.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row gap-3 justify-center">
            <Button asChild size="lg">
              <Link href="/dashboard">Open Recruiter Dashboard</Link>
            </Button>
            <Button asChild size="lg" variant="outline" className="gap-2">
              <a href="mailto:hello@aanya.ai">
                <Mail className="h-4 w-4" />
                Talk to Sales
              </a>
            </Button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t py-8">
        <div className="container flex flex-col md:flex-row items-center justify-between gap-2 text-xs text-muted-foreground">
          <div>© 2026 Aanya AI · Made in India for Indian hiring</div>
          <div className="flex items-center gap-4">
            <span>Privacy</span>
            <span>Terms</span>
            <span>Security</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
