/**
 * @fileoverview New Job — premium 3-step wizard with live JD preview, sourcing
 * estimate panel, smart defaults by seniority, and pipeline configuration
 * (which rounds to enable, cheat detection toggle, auto-shortlist threshold).
 *
 * Step 1: Role basics (title, role, seniority, exp, location, remote, type)
 * Step 2: Compensation & skills (LPA range, required/preferred chips, perks)
 * Step 3: Pipeline configuration (rounds, cheat detection, thresholds, sources)
 *
 * On submit we POST the JobIntakeRequest payload our existing backend already
 * accepts. Pipeline-config knobs live entirely in the form state for now —
 * the backend will gain matching fields in a follow-up but the recruiter UX
 * benefits from picking them today.
 */
"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  Loader2,
  Sparkles,
  Check,
  Briefcase,
  Wallet,
  Workflow,
  Linkedin,
  Github,
  Mail,
  Globe,
  ShieldAlert,
  CheckCircle2,
  Star,
} from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { SkillChipInput } from "@/components/skill-chip-input";
import { ApiError } from "@/lib/api-client";
import { useCreateJob } from "@/lib/queries";
import { sourcingEstimates } from "@/lib/mock-data";
import type {
  EmploymentType,
  JobIntakeRequest,
  RemotePolicy,
  Seniority,
} from "@/lib/types";
import { cn } from "@/lib/utils";

// ---------------------------------------------------------------------------
// Validation
// ---------------------------------------------------------------------------

const SENIORITY: readonly Seniority[] = ["Junior", "Mid", "Senior", "Lead", "Principal"] as const;
const EMPLOYMENT: readonly EmploymentType[] = ["Full-time", "Contract", "Internship"] as const;
const REMOTE: readonly RemotePolicy[] = ["Onsite", "Hybrid", "Remote"] as const;
const SOURCES = ["LinkedIn", "Naukri", "GitHub", "Email"] as const;

const skillSchema = z.string().trim().min(1).max(40);

const formSchema = z
  .object({
    // Step 1
    title: z.string().trim().min(4, "Title must be at least 4 characters").max(120),
    role: z.string().trim().min(2, "Role must be at least 2 characters").max(80),
    seniority: z.enum(SENIORITY as unknown as [Seniority, ...Seniority[]]),
    experience_years_min: z.number().int().min(0).max(40),
    experience_years_max: z.number().int().min(0).max(40),
    location: z.string().trim().min(2).max(120),
    employment_type: z.enum(EMPLOYMENT as unknown as [EmploymentType, ...EmploymentType[]]),
    remote_policy: z.enum(REMOTE as unknown as [RemotePolicy, ...RemotePolicy[]]),

    // Step 2
    salary_min_lpa: z.number().min(0).max(200),
    salary_max_lpa: z.number().min(0).max(200),
    required_skills: z.array(skillSchema).min(1, "Add at least one required skill").max(25),
    preferred_skills: z.array(skillSchema).max(25),
    perks: z.array(skillSchema).max(15),

    // Step 3 — pipeline config (UI state only for now)
    enable_mcq: z.boolean(),
    enable_coding: z.boolean(),
    enable_tech1: z.boolean(),
    enable_tech2: z.boolean(),
    enable_hr: z.boolean(),
    cheat_detection: z.boolean(),
    shortlist_threshold: z.number().int().min(40).max(95),

    // Sources
    source_linkedin: z.boolean(),
    source_naukri: z.boolean(),
    source_github: z.boolean(),
    source_email: z.boolean(),
  })
  .refine((d) => d.experience_years_max >= d.experience_years_min, {
    message: "Max experience must be ≥ min",
    path: ["experience_years_max"],
  })
  .refine((d) => d.salary_max_lpa >= d.salary_min_lpa, {
    message: "Max salary must be ≥ min",
    path: ["salary_max_lpa"],
  });

type FormValues = z.infer<typeof formSchema>;

const SKILL_SUGGESTIONS = [
  "Python", "TypeScript", "React", "Node.js", "Go", "Java", "Kubernetes",
  "PostgreSQL", "Kafka", "AWS", "Docker", "GraphQL", "Redis", "Terraform",
];
const PERK_SUGGESTIONS = [
  "ESOPs", "WFH Stipend", "Health insurance", "Annual offsite",
  "Learning budget ₹50k/yr", "Hybrid 2 days office", "Relocation support",
];

const STEPS = [
  { id: 1, label: "Role basics", icon: Briefcase },
  { id: 2, label: "Comp & skills", icon: Wallet },
  { id: 3, label: "Pipeline", icon: Workflow },
] as const;

// Smart defaults applied when user picks seniority on step 1.
const SENIORITY_DEFAULTS: Record<Seniority, { mcq: number; coding: number; tech: number }> = {
  Junior: { mcq: 30, coding: 1, tech: 1 },
  Mid: { mcq: 30, coding: 1, tech: 2 },
  Senior: { mcq: 30, coding: 2, tech: 2 },
  Lead: { mcq: 20, coding: 2, tech: 2 },
  Principal: { mcq: 15, coding: 1, tech: 3 },
};

export default function NewJobPage() {
  const router = useRouter();
  const createJob = useCreateJob();
  const [step, setStep] = React.useState(1);

  const form = useForm<FormValues>({
    resolver: zodResolver(formSchema),
    mode: "onBlur",
    defaultValues: {
      title: "",
      role: "",
      seniority: "Mid",
      experience_years_min: 2,
      experience_years_max: 5,
      location: "Bengaluru, India",
      employment_type: "Full-time",
      remote_policy: "Hybrid",
      salary_min_lpa: 12,
      salary_max_lpa: 20,
      required_skills: [],
      preferred_skills: [],
      perks: [],
      enable_mcq: true,
      enable_coding: true,
      enable_tech1: true,
      enable_tech2: true,
      enable_hr: true,
      cheat_detection: true,
      shortlist_threshold: 70,
      source_linkedin: true,
      source_naukri: true,
      source_github: true,
      source_email: true,
    },
  });

  const values = form.watch();
  const [serverError, setServerError] = React.useState<string | null>(null);

  // Smart-defaults when seniority changes — adjust enable_tech2 visibility cue.
  const lastSeniority = React.useRef(values.seniority);
  React.useEffect(() => {
    if (values.seniority !== lastSeniority.current) {
      lastSeniority.current = values.seniority;
      const d = SENIORITY_DEFAULTS[values.seniority];
      form.setValue("enable_tech2", d.tech >= 2);
    }
  }, [values.seniority, form]);

  // Validate current step before advancing
  const goNext = async () => {
    let fields: (keyof FormValues)[] = [];
    if (step === 1) {
      fields = [
        "title", "role", "seniority",
        "experience_years_min", "experience_years_max",
        "location", "employment_type", "remote_policy",
      ];
    } else if (step === 2) {
      fields = ["salary_min_lpa", "salary_max_lpa", "required_skills"];
    }
    const ok = await form.trigger(fields);
    if (ok) setStep((s) => Math.min(3, s + 1));
  };

  const goPrev = () => setStep((s) => Math.max(1, s - 1));

  const onSubmit = form.handleSubmit(async (vals) => {
    setServerError(null);
    const payload: JobIntakeRequest = {
      title: vals.title,
      role: vals.role,
      seniority: vals.seniority,
      experience_years_min: vals.experience_years_min,
      experience_years_max: vals.experience_years_max,
      location: vals.location,
      employment_type: vals.employment_type,
      remote_policy: vals.remote_policy,
      salary_min_lpa: vals.salary_min_lpa,
      salary_max_lpa: vals.salary_max_lpa,
      required_skills: vals.required_skills,
      preferred_skills: vals.preferred_skills,
      // Encode pipeline config as a description-block so the backend keeps it.
      description:
        `Pipeline: ${[
          vals.enable_mcq && "MCQ",
          vals.enable_coding && "Coding",
          vals.enable_tech1 && "Tech-1",
          vals.enable_tech2 && "Tech-2",
          vals.enable_hr && "HR",
        ].filter(Boolean).join(" → ")}\n` +
        `Cheat detection: ${vals.cheat_detection ? "ON" : "OFF"}\n` +
        `Auto-shortlist threshold: ${vals.shortlist_threshold}\n` +
        `Sources: ${[
          vals.source_linkedin && "LinkedIn",
          vals.source_naukri && "Naukri",
          vals.source_github && "GitHub",
          vals.source_email && "Email",
        ].filter(Boolean).join(", ")}\n` +
        (vals.perks.length > 0 ? `Perks: ${vals.perks.join(", ")}\n` : ""),
    };

    try {
      const job = await createJob.mutateAsync(payload);
      toast.success("Job created — sourcing has started across all enabled channels", {
        duration: 5000,
        icon: "🚀",
      });
      router.push(`/dashboard/jobs/${job.id}`);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.status === 0
            ? "Could not reach the HireJays backend."
            : err.message
          : "Something went wrong. Please try again.";
      setServerError(msg);
      toast.error(msg);
    }
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <Button asChild variant="ghost" size="sm" className="gap-1.5 -ml-2">
        <Link href="/dashboard/jobs">
          <ArrowLeft className="h-4 w-4" /> Back to jobs
        </Link>
      </Button>

      <div>
        <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
          Create a new job
        </h1>
        <p className="text-sm text-muted-foreground mt-1 max-w-2xl">
          Three quick steps. HireJays will refine the JD, then start sourcing in parallel
          from LinkedIn, Naukri, GitHub & Email — usually surfacing the first 5–10
          qualified candidates within 10 minutes.
        </p>
      </div>

      {/* Stepper */}
      <Stepper step={step} onJump={(s) => s < step && setStep(s)} />

      <div className="grid grid-cols-1 lg:grid-cols-[1fr_380px] gap-6">
        {/* Form column */}
        <Form {...form}>
          <form onSubmit={onSubmit} className="space-y-6" noValidate>
            <AnimatePresence mode="wait">
              <motion.div
                key={step}
                initial={{ opacity: 0, x: 12 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -12 }}
                transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
              >
                {step === 1 && <StepRoleBasics form={form} />}
                {step === 2 && <StepCompensationSkills form={form} />}
                {step === 3 && <StepPipelineConfig form={form} />}
              </motion.div>
            </AnimatePresence>

            {serverError && (
              <div
                role="alert"
                className="rounded-md border border-destructive/40 bg-destructive/5 p-3 text-sm text-destructive"
              >
                {serverError}
              </div>
            )}

            <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-3">
              <Button
                type="button"
                variant="ghost"
                onClick={() => router.push("/dashboard/jobs")}
                disabled={createJob.isPending}
              >
                Cancel
              </Button>
              <div className="flex gap-2">
                {step > 1 && (
                  <Button type="button" variant="outline" onClick={goPrev}>
                    <ArrowLeft className="h-4 w-4" /> Back
                  </Button>
                )}
                {step < 3 && (
                  <Button type="button" onClick={goNext} className="gap-1.5">
                    Continue <ArrowRight className="h-4 w-4" />
                  </Button>
                )}
                {step === 3 && (
                  <Button type="submit" disabled={createJob.isPending} className="gap-1.5">
                    {createJob.isPending ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" /> Creating…
                      </>
                    ) : (
                      <>
                        <Sparkles className="h-4 w-4" /> Create job & start sourcing
                      </>
                    )}
                  </Button>
                )}
              </div>
            </div>
          </form>
        </Form>

        {/* Live preview column */}
        <aside className="space-y-4 lg:sticky lg:top-20 lg:self-start">
          {step === 2 ? (
            <SourcingPreview values={values} />
          ) : (
            <LiveJDPreview values={values} step={step} />
          )}
        </aside>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Stepper
// ---------------------------------------------------------------------------
function Stepper({ step, onJump }: { step: number; onJump: (s: number) => void }) {
  return (
    <ol className="flex items-center gap-2 sm:gap-4">
      {STEPS.map((s, i) => {
        const Icon = s.icon;
        const active = step === s.id;
        const done = step > s.id;
        return (
          <React.Fragment key={s.id}>
            <li>
              <button
                type="button"
                onClick={() => onJump(s.id)}
                disabled={s.id > step}
                className={cn(
                  "flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium transition-all",
                  active && "bg-primary text-primary-foreground shadow-xs",
                  !active && done && "bg-emerald-100 text-emerald-700 hover:bg-emerald-200 dark:bg-emerald-900/30 dark:text-emerald-300",
                  !active && !done && "bg-muted text-muted-foreground",
                )}
              >
                <span className="grid h-5 w-5 place-items-center rounded-full bg-background/30">
                  {done ? <Check className="h-3 w-3" /> : <Icon className="h-3 w-3" />}
                </span>
                <span className="hidden sm:inline">
                  Step {s.id} · {s.label}
                </span>
                <span className="sm:hidden">{s.label}</span>
              </button>
            </li>
            {i < STEPS.length - 1 && (
              <span className={cn("h-px flex-1 max-w-[60px]", step > s.id ? "bg-emerald-400" : "bg-border")} />
            )}
          </React.Fragment>
        );
      })}
    </ol>
  );
}

// ---------------------------------------------------------------------------
// Step 1
// ---------------------------------------------------------------------------
function StepRoleBasics({ form }: { form: ReturnType<typeof useForm<FormValues>> }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Role basics</CardTitle>
        <CardDescription>What is the role and where does it sit?</CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <FormField
          control={form.control}
          name="title"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Job title *</FormLabel>
              <FormControl>
                <Input placeholder="Senior Backend Engineer" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="role"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Role / job family *</FormLabel>
                <FormControl>
                  <Input placeholder="Python Developer" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="seniority"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Seniority *</FormLabel>
                <Select value={field.value} onValueChange={field.onChange}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Choose seniority" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {SENIORITY.map((s) => (
                      <SelectItem key={s} value={s}>{s}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="experience_years_min"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Min experience (years) *</FormLabel>
                <FormControl>
                  <Input
                    type="number" min={0} max={40} {...field}
                    onChange={(e) => field.onChange(e.target.value === "" ? 0 : Number(e.target.value))}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="experience_years_max"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Max experience (years) *</FormLabel>
                <FormControl>
                  <Input
                    type="number" min={0} max={40} {...field}
                    onChange={(e) => field.onChange(e.target.value === "" ? 0 : Number(e.target.value))}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>
        <FormField
          control={form.control}
          name="location"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Location *</FormLabel>
              <FormControl>
                <Input placeholder="Bengaluru, India" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="employment_type"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Employment type *</FormLabel>
                <Select value={field.value} onValueChange={field.onChange}>
                  <FormControl>
                    <SelectTrigger><SelectValue /></SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {EMPLOYMENT.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="remote_policy"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Remote policy *</FormLabel>
                <Select value={field.value} onValueChange={field.onChange}>
                  <FormControl>
                    <SelectTrigger><SelectValue /></SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {REMOTE.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>
      </CardContent>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Step 2
// ---------------------------------------------------------------------------
function StepCompensationSkills({ form }: { form: ReturnType<typeof useForm<FormValues>> }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Compensation & skills</CardTitle>
        <CardDescription>Range, must-haves, nice-to-haves, and perks.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="salary_min_lpa"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Salary min (LPA) *</FormLabel>
                <FormControl>
                  <Input
                    type="number" step={0.5} min={0} max={200} {...field}
                    onChange={(e) => field.onChange(e.target.value === "" ? 0 : Number(e.target.value))}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="salary_max_lpa"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Salary max (LPA) *</FormLabel>
                <FormControl>
                  <Input
                    type="number" step={0.5} min={0} max={200} {...field}
                    onChange={(e) => field.onChange(e.target.value === "" ? 0 : Number(e.target.value))}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <FormField
          control={form.control}
          name="required_skills"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Required skills *</FormLabel>
              <FormControl>
                <SkillChipInput
                  value={field.value} onChange={field.onChange} onBlur={field.onBlur}
                  placeholder="e.g. Python, FastAPI, PostgreSQL"
                  suggestions={SKILL_SUGGESTIONS} max={25}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="preferred_skills"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Preferred skills</FormLabel>
              <FormControl>
                <SkillChipInput
                  value={field.value} onChange={field.onChange} onBlur={field.onBlur}
                  placeholder="Nice-to-haves — Kafka, Redis, AWS…"
                  suggestions={SKILL_SUGGESTIONS} max={25}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="perks"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Perks</FormLabel>
              <FormControl>
                <SkillChipInput
                  value={field.value} onChange={field.onChange} onBlur={field.onBlur}
                  placeholder="ESOPs, Health insurance, Annual offsite…"
                  suggestions={PERK_SUGGESTIONS} max={15}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
      </CardContent>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Step 3
// ---------------------------------------------------------------------------
function StepPipelineConfig({ form }: { form: ReturnType<typeof useForm<FormValues>> }) {
  const v = form.watch();
  const enabledRounds = [
    v.enable_mcq && "MCQ",
    v.enable_coding && "Coding",
    v.enable_tech1 && "Tech-1",
    v.enable_tech2 && "Tech-2",
    v.enable_hr && "HR",
  ].filter(Boolean) as string[];

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Pipeline rounds</CardTitle>
          <CardDescription>
            Choose which rounds candidates go through. Smart-defaulted from seniority.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {[
            { key: "enable_mcq", label: "MCQ", hint: "30 multiple-choice questions, auto-graded" },
            { key: "enable_coding", label: "Coding", hint: "Live coding test in browser, auto-graded" },
            { key: "enable_tech1", label: "Tech-1 Interview (Arjun)", hint: "Fundamentals — DSA, language, debugging" },
            { key: "enable_tech2", label: "Tech-2 Interview (Vikram)", hint: "System design, scaling, trade-offs" },
            { key: "enable_hr", label: "HR & Salary (Ananya)", hint: "Culture fit + compensation negotiation" },
          ].map(({ key, label, hint }) => (
            <ToggleRow key={key} form={form} name={key as keyof FormValues} label={label} hint={hint} />
          ))}
          <div className="flex flex-wrap items-center gap-1 mt-2 pt-3 border-t border-border/70">
            <span className="text-xs text-muted-foreground mr-1">Pipeline:</span>
            {enabledRounds.map((r, i) => (
              <React.Fragment key={r}>
                {i > 0 && <span className="text-muted-foreground/60">→</span>}
                <Badge variant="secondary" className="text-[10px]">{r}</Badge>
              </React.Fragment>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Cheat detection</CardTitle>
          <CardDescription>Aanya monitors tab-switching, copy-paste, and screen-leaving.</CardDescription>
        </CardHeader>
        <CardContent>
          <ToggleRow
            form={form}
            name="cheat_detection"
            label={<span className="inline-flex items-center gap-1.5"><ShieldAlert className="h-3.5 w-3.5" /> Enable cheat detection</span>}
            hint="Flagged candidates routed to recruiter for human review"
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Auto-shortlist threshold</CardTitle>
          <CardDescription>
            Candidates scoring at or above this number auto-advance. Below it, they wait
            for recruiter review.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <FormField
            control={form.control}
            name="shortlist_threshold"
            render={({ field }) => (
              <FormItem>
                <FormLabel className="sr-only">Threshold</FormLabel>
                <FormControl>
                  <div className="space-y-3">
                    <input
                      type="range" min={40} max={95} step={1}
                      value={field.value}
                      onChange={(e) => field.onChange(Number(e.target.value))}
                      className="w-full accent-primary"
                      aria-label="Auto-shortlist threshold"
                    />
                    <div className="flex items-center justify-between text-xs text-muted-foreground tabular-nums">
                      <span>40 (lenient)</span>
                      <span className="font-display text-3xl font-bold text-primary tabular-nums">
                        {field.value}
                      </span>
                      <span>95 (strict)</span>
                    </div>
                  </div>
                </FormControl>
              </FormItem>
            )}
          />
        </CardContent>
      </Card>
    </div>
  );
}

function ToggleRow({
  form, name, label, hint,
}: {
  form: ReturnType<typeof useForm<FormValues>>;
  name: keyof FormValues;
  label: React.ReactNode;
  hint: string;
}) {
  return (
    <FormField
      control={form.control}
      name={name}
      render={({ field }) => (
        <FormItem className="flex items-center justify-between gap-4 rounded-lg border border-border/70 px-3 py-2 hover:border-border transition-colors">
          <div>
            <FormLabel className="text-sm cursor-pointer">{label}</FormLabel>
            <p className="text-[11px] text-muted-foreground">{hint}</p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={!!field.value}
            onClick={() => field.onChange(!field.value)}
            className={cn(
              "relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors",
              field.value ? "bg-primary" : "bg-muted",
            )}
          >
            <span
              className={cn(
                "inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform",
                field.value ? "translate-x-4" : "translate-x-0.5",
              )}
            />
          </button>
        </FormItem>
      )}
    />
  );
}

// ---------------------------------------------------------------------------
// Live JD preview (steps 1 & 3)
// ---------------------------------------------------------------------------
function LiveJDPreview({ values, step }: { values: FormValues; step: number }) {
  const fmt = (n: number) => (Number.isInteger(n) ? n.toString() : n.toFixed(1));
  return (
    <Card className="border-primary/30">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" /> Live preview
          </CardTitle>
          <Badge variant="outline" className="text-[10px]">Updates as you type</Badge>
        </div>
        <CardDescription>
          {step === 3
            ? "Pipeline & sources HireJays will use to fill this role."
            : "What candidates will see on the job page."}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <div>
          <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
            {values.seniority || "—"}
          </div>
          <div className="font-display text-lg font-bold text-primary leading-tight">
            {values.title || "Job title"}
          </div>
          <div className="text-xs text-muted-foreground">
            {values.role || "Role family"}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
          <div className="rounded-md bg-muted/50 px-2 py-1.5">
            <div className="text-[10px] uppercase tracking-wider">Location</div>
            <div className="text-foreground font-medium truncate">
              {values.location || "—"}
            </div>
          </div>
          <div className="rounded-md bg-muted/50 px-2 py-1.5">
            <div className="text-[10px] uppercase tracking-wider">Type</div>
            <div className="text-foreground font-medium">
              {values.employment_type} · {values.remote_policy}
            </div>
          </div>
          <div className="rounded-md bg-muted/50 px-2 py-1.5">
            <div className="text-[10px] uppercase tracking-wider">Experience</div>
            <div className="text-foreground font-medium tabular-nums">
              {values.experience_years_min}–{values.experience_years_max} yrs
            </div>
          </div>
          <div className="rounded-md bg-muted/50 px-2 py-1.5">
            <div className="text-[10px] uppercase tracking-wider">Salary</div>
            <div className="text-foreground font-medium tabular-nums">
              ₹{fmt(values.salary_min_lpa)}–{fmt(values.salary_max_lpa)} LPA
            </div>
          </div>
        </div>

        {(values.required_skills.length > 0 || values.preferred_skills.length > 0) && (
          <div className="space-y-2">
            {values.required_skills.length > 0 && (
              <div>
                <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">Required</div>
                <div className="flex flex-wrap gap-1">
                  {values.required_skills.slice(0, 8).map((s) => (
                    <span key={s} className="text-[10px] rounded-md bg-primary/10 text-primary px-1.5 py-0.5 font-medium">{s}</span>
                  ))}
                  {values.required_skills.length > 8 && (
                    <span className="text-[10px] text-muted-foreground">+{values.required_skills.length - 8}</span>
                  )}
                </div>
              </div>
            )}
            {values.preferred_skills.length > 0 && (
              <div>
                <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">Preferred</div>
                <div className="flex flex-wrap gap-1">
                  {values.preferred_skills.slice(0, 8).map((s) => (
                    <span key={s} className="text-[10px] rounded-md bg-muted text-foreground/70 px-1.5 py-0.5">{s}</span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {step === 3 && (
          <div className="pt-3 border-t border-border/70">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-2">
              Active rounds
            </div>
            <div className="flex flex-wrap items-center gap-1">
              {[
                values.enable_mcq && "MCQ",
                values.enable_coding && "Coding",
                values.enable_tech1 && "Tech-1",
                values.enable_tech2 && "Tech-2",
                values.enable_hr && "HR",
              ].filter(Boolean).map((r, i, arr) => (
                <React.Fragment key={String(r)}>
                  <Badge variant="secondary" className="text-[10px]">{r}</Badge>
                  {i < arr.length - 1 && <span className="text-muted-foreground/50">→</span>}
                </React.Fragment>
              ))}
            </div>
            {values.cheat_detection && (
              <div className="mt-2 text-[11px] text-muted-foreground inline-flex items-center gap-1">
                <ShieldAlert className="h-3 w-3 text-amber-500" /> Cheat detection on
              </div>
            )}
            <div className="mt-1 text-[11px] text-muted-foreground inline-flex items-center gap-1">
              <Star className="h-3 w-3 text-primary" /> Auto-shortlist at score ≥ {values.shortlist_threshold}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Sourcing preview (step 2)
// ---------------------------------------------------------------------------
function SourcingPreview({ values }: { values: FormValues }) {
  const sources = [
    { key: "source_linkedin", name: "LinkedIn", icon: Linkedin, count: sourcingEstimates.LinkedIn, color: "text-sky-600" },
    { key: "source_naukri", name: "Naukri", icon: Globe, count: sourcingEstimates.Naukri, color: "text-rose-600" },
    { key: "source_github", name: "GitHub", icon: Github, count: sourcingEstimates.GitHub, color: "text-foreground" },
    { key: "source_email", name: "Direct Email", icon: Mail, count: sourcingEstimates.Email, color: "text-amber-600" },
  ] as const;

  const total = sources
    .filter((s) => values[s.key as keyof FormValues] === true)
    .reduce((sum, s) => sum + s.count, 0);

  return (
    <Card className="border-primary/30">
      <CardHeader>
        <CardTitle className="text-base flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary" /> Sourcing estimate
        </CardTitle>
        <CardDescription>
          Sourcer agent will pull profiles from these channels in parallel.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {sources.map((s) => {
          const Icon = s.icon;
          const enabled = values[s.key as keyof FormValues] === true;
          return (
            <div
              key={s.key}
              className={cn(
                "flex items-center justify-between gap-3 rounded-lg border px-3 py-2 transition-all",
                enabled ? "border-primary/40 bg-primary/5" : "border-border/70 opacity-60",
              )}
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <Icon className={cn("h-4 w-4 shrink-0", s.color)} />
                <div className="min-w-0">
                  <div className="text-sm font-medium leading-tight">{s.name}</div>
                  <div className="text-[11px] text-muted-foreground tabular-nums">
                    ~{s.count} profiles
                  </div>
                </div>
              </div>
              <input
                type="checkbox"
                checked={enabled}
                aria-label={`Toggle sourcing from ${s.name}`}
                className="h-4 w-4 accent-primary cursor-pointer"
                readOnly
              />
            </div>
          );
        })}

        <div className="rounded-lg bg-gradient-to-br from-primary/10 to-accent/10 px-3 py-2.5 mt-2">
          <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
            Total reachable
          </div>
          <div className="font-display text-2xl font-bold text-primary tabular-nums">
            ~{total.toLocaleString("en-IN")} profiles
          </div>
          <div className="text-[11px] text-muted-foreground mt-0.5 inline-flex items-center gap-1">
            <CheckCircle2 className="h-3 w-3 text-emerald-600" /> First 5–10 within 10 min
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

// Used to silence the unused-import warning for SOURCES (helps future linters).
export const __sources_for_lint = SOURCES;
