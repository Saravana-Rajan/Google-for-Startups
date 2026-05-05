"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowLeft, Loader2, Sparkles } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import {
  Form,
  FormControl,
  FormDescription,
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
import type {
  EmploymentType,
  JobIntakeRequest,
  RemotePolicy,
  Seniority,
} from "@/lib/types";

// ---------------------------------------------------------------------------
// Validation schema
// ---------------------------------------------------------------------------
//
// Notes on the rules below:
//  - title          : 4–120 chars, trimmed
//  - role           : 2–80 chars, trimmed
//  - seniority      : enum
//  - exp_min/max    : integers, 0–40, max ≥ min
//  - location       : non-empty
//  - employment     : enum
//  - remote_policy  : enum
//  - salary_min/max : positive numbers, ≤ 200 LPA, max ≥ min
//  - required_skills: at least 1, at most 25, each 1–40 chars
//  - preferred     : at most 25, each 1–40 chars
//  - description    : optional, ≤ 4000 chars

const SENIORITY: readonly Seniority[] = [
  "Junior",
  "Mid",
  "Senior",
  "Lead",
  "Principal",
] as const;

const EMPLOYMENT: readonly EmploymentType[] = [
  "Full-time",
  "Contract",
  "Internship",
] as const;

const REMOTE: readonly RemotePolicy[] = ["Onsite", "Hybrid", "Remote"] as const;

const skillSchema = z
  .string()
  .trim()
  .min(1, "Skill cannot be empty")
  .max(40, "Skill must be ≤ 40 characters");

const formSchema = z
  .object({
    title: z
      .string()
      .trim()
      .min(4, "Title must be at least 4 characters")
      .max(120, "Title must be ≤ 120 characters"),
    role: z
      .string()
      .trim()
      .min(2, "Role must be at least 2 characters")
      .max(80, "Role must be ≤ 80 characters"),
    seniority: z.enum(SENIORITY as unknown as [Seniority, ...Seniority[]]),
    experience_years_min: z
      .number({ invalid_type_error: "Enter a number" })
      .int("Must be a whole number")
      .min(0, "Must be ≥ 0")
      .max(40, "Must be ≤ 40"),
    experience_years_max: z
      .number({ invalid_type_error: "Enter a number" })
      .int("Must be a whole number")
      .min(0, "Must be ≥ 0")
      .max(40, "Must be ≤ 40"),
    location: z
      .string()
      .trim()
      .min(2, "Location is required")
      .max(120, "Location must be ≤ 120 characters"),
    employment_type: z.enum(
      EMPLOYMENT as unknown as [EmploymentType, ...EmploymentType[]]
    ),
    remote_policy: z.enum(
      REMOTE as unknown as [RemotePolicy, ...RemotePolicy[]]
    ),
    salary_min_lpa: z
      .number({ invalid_type_error: "Enter a number" })
      .min(0, "Must be ≥ 0")
      .max(200, "Must be ≤ 200 LPA"),
    salary_max_lpa: z
      .number({ invalid_type_error: "Enter a number" })
      .min(0, "Must be ≥ 0")
      .max(200, "Must be ≤ 200 LPA"),
    required_skills: z
      .array(skillSchema)
      .min(1, "Add at least one required skill")
      .max(25, "At most 25 skills"),
    preferred_skills: z.array(skillSchema).max(25, "At most 25 skills"),
    description: z
      .string()
      .trim()
      .max(4000, "Description must be ≤ 4000 characters")
      .optional()
      .or(z.literal("")),
  })
  .refine(
    (d) => d.experience_years_max >= d.experience_years_min,
    {
      message: "Max experience must be ≥ min",
      path: ["experience_years_max"],
    }
  )
  .refine((d) => d.salary_max_lpa >= d.salary_min_lpa, {
    message: "Max salary must be ≥ min",
    path: ["salary_max_lpa"],
  });

type FormValues = z.infer<typeof formSchema>;

const SKILL_SUGGESTIONS = [
  "Python",
  "TypeScript",
  "React",
  "Node.js",
  "Go",
  "Java",
  "Kubernetes",
  "PostgreSQL",
  "Kafka",
  "AWS",
  "Docker",
  "GraphQL",
];

export default function NewJobPage() {
  const router = useRouter();
  const createJob = useCreateJob();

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
      description: "",
    },
  });

  const [serverError, setServerError] = React.useState<string | null>(null);

  const onSubmit = form.handleSubmit(async (values) => {
    setServerError(null);
    const payload: JobIntakeRequest = {
      title: values.title,
      role: values.role,
      seniority: values.seniority,
      experience_years_min: values.experience_years_min,
      experience_years_max: values.experience_years_max,
      location: values.location,
      employment_type: values.employment_type,
      remote_policy: values.remote_policy,
      salary_min_lpa: values.salary_min_lpa,
      salary_max_lpa: values.salary_max_lpa,
      required_skills: values.required_skills,
      preferred_skills: values.preferred_skills,
      description: values.description?.trim() ? values.description.trim() : undefined,
    };

    try {
      const job = await createJob.mutateAsync(payload);
      toast.success(
        "Job created — sourcing candidates from LinkedIn, Naukri, Email, GitHub…",
        { duration: 5000 }
      );
      router.push(`/dashboard/jobs/${job.id}`);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.status === 0
            ? "Could not reach the HireJays backend. Is it running on NEXT_PUBLIC_API_URL?"
            : err.message
          : "Something went wrong. Please try again.";
      setServerError(msg);
      toast.error(msg);
    }
  });

  return (
    <div className="space-y-6 animate-fade-in max-w-4xl">
      <Button asChild variant="ghost" size="sm" className="gap-1.5 -ml-2">
        <Link href="/dashboard/jobs">
          <ArrowLeft className="h-4 w-4" /> Back to jobs
        </Link>
      </Button>

      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
            Create a new job
          </h1>
          <p className="text-sm text-muted-foreground mt-1 max-w-2xl">
            Once you submit, HireJays will refine the JD, then start sourcing from
            LinkedIn, Naukri, Email, and GitHub in parallel — usually surfacing
            the first 5–10 qualified candidates within 10 minutes.
          </p>
        </div>
      </div>

      <Form {...form}>
        <form onSubmit={onSubmit} className="space-y-6" noValidate>
          {/* The basics */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">The basics</CardTitle>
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
                      <FormDescription>
                        Used by the Sourcer agent for keyword matching.
                      </FormDescription>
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
                      <Select
                        value={field.value}
                        onValueChange={field.onChange}
                      >
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder="Choose seniority" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {SENIORITY.map((s) => (
                            <SelectItem key={s} value={s}>
                              {s}
                            </SelectItem>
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
                          type="number"
                          inputMode="numeric"
                          min={0}
                          max={40}
                          {...field}
                          onChange={(e) =>
                            field.onChange(
                              e.target.value === "" ? 0 : Number(e.target.value)
                            )
                          }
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
                          type="number"
                          inputMode="numeric"
                          min={0}
                          max={40}
                          {...field}
                          onChange={(e) =>
                            field.onChange(
                              e.target.value === "" ? 0 : Number(e.target.value)
                            )
                          }
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Location, employment, comp */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Location, employment & comp</CardTitle>
              <CardDescription>
                Helps HireJays filter candidates by geography and budget.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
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
                          <SelectTrigger>
                            <SelectValue placeholder="Choose type" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {EMPLOYMENT.map((s) => (
                            <SelectItem key={s} value={s}>
                              {s}
                            </SelectItem>
                          ))}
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
                          <SelectTrigger>
                            <SelectValue placeholder="Choose policy" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {REMOTE.map((s) => (
                            <SelectItem key={s} value={s}>
                              {s}
                            </SelectItem>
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
                  name="salary_min_lpa"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Salary min (LPA) *</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          inputMode="decimal"
                          step={0.5}
                          min={0}
                          max={200}
                          {...field}
                          onChange={(e) =>
                            field.onChange(
                              e.target.value === "" ? 0 : Number(e.target.value)
                            )
                          }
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
                          type="number"
                          inputMode="decimal"
                          step={0.5}
                          min={0}
                          max={200}
                          {...field}
                          onChange={(e) =>
                            field.onChange(
                              e.target.value === "" ? 0 : Number(e.target.value)
                            )
                          }
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Skills */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Skills</CardTitle>
              <CardDescription>
                Type a skill and press Enter (or comma) to add it as a chip.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <FormField
                control={form.control}
                name="required_skills"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Required skills *</FormLabel>
                    <FormControl>
                      <SkillChipInput
                        value={field.value}
                        onChange={field.onChange}
                        onBlur={field.onBlur}
                        placeholder="e.g. Python, FastAPI, PostgreSQL"
                        suggestions={SKILL_SUGGESTIONS}
                        max={25}
                      />
                    </FormControl>
                    <FormDescription>
                      Candidates must match at least 60% of these to advance.
                    </FormDescription>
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
                        value={field.value}
                        onChange={field.onChange}
                        onBlur={field.onBlur}
                        placeholder="Nice-to-haves — Kafka, Redis, AWS…"
                        suggestions={SKILL_SUGGESTIONS}
                        max={25}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* Description */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Description</CardTitle>
              <CardDescription>
                Optional — HireJays will polish this into a candidate-facing JD.
                Drop in your rough notes and let the JD Refiner do the rest.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <FormField
                control={form.control}
                name="description"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="sr-only">Description</FormLabel>
                    <FormControl>
                      <Textarea
                        rows={8}
                        placeholder="Paste your raw notes — bullet points, what the team does, what success looks like in 6 months, etc."
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {serverError && (
            <div
              role="alert"
              className="rounded-md border border-destructive/40 bg-destructive/5 p-3 text-sm text-destructive"
            >
              {serverError}
            </div>
          )}

          <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push("/dashboard/jobs")}
              disabled={createJob.isPending}
            >
              Cancel
            </Button>
            <Button type="submit" className="gap-1.5" disabled={createJob.isPending}>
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
          </div>
        </form>
      </Form>
    </div>
  );
}
