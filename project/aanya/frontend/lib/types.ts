// Shared TypeScript types matching the Aanya backend Pydantic models.
// Keep these in sync with backend/api/schemas/*.py.

export type EmploymentType = "Full-time" | "Contract" | "Internship";
export type RemotePolicy = "Onsite" | "Hybrid" | "Remote";
export type Seniority = "Junior" | "Mid" | "Senior" | "Lead" | "Principal";

export type JobStatusApi =
  | "draft"
  | "open"
  | "paused"
  | "closed";

export interface JobIntakeRequest {
  title: string;
  role: string;
  seniority?: Seniority;
  experience_years_min: number;
  experience_years_max: number;
  location: string;
  employment_type: EmploymentType;
  remote_policy?: RemotePolicy;
  salary_min_lpa: number;
  salary_max_lpa: number;
  required_skills: string[];
  preferred_skills: string[];
  description?: string;
}

export interface RefinedJD {
  title: string;
  summary: string;
  responsibilities: string[];
  must_have: string[];
  nice_to_have: string[];
  compensation: string;
  raw_markdown: string;
}

export interface Job {
  id: string;
  title: string;
  role: string;
  seniority?: Seniority;
  experience_years_min: number;
  experience_years_max: number;
  location: string;
  employment_type: EmploymentType;
  remote_policy?: RemotePolicy;
  salary_min_lpa: number;
  salary_max_lpa: number;
  required_skills: string[];
  preferred_skills: string[];
  description?: string;
  refined_jd?: RefinedJD;
  status: JobStatusApi;
  candidate_count: number;
  created_at: string; // ISO
  updated_at: string; // ISO
  company?: string;
}

export type CandidateSource =
  | "Naukri"
  | "LinkedIn"
  | "Referral"
  | "Internal"
  | "Career Site"
  | "Email"
  | "GitHub";

export interface Candidate {
  id: string;
  name: string;
  email: string;
  phone?: string;
  source: CandidateSource;
  current_company?: string;
  current_location?: string;
  experience_years: number;
  expected_lpa?: number;
  resume_url?: string;
  resume_summary?: string;
  github_url?: string;
  linkedin_url?: string;
  skills: string[];
  created_at: string;
}

export type ApplicationStage =
  | "Sourced"
  | "Screened"
  | "MCQ"
  | "Coding"
  | "Tech1"
  | "Tech2"
  | "HR"
  | "Offered"
  | "Hired"
  | "Rejected"
  | "Withdrawn";

export interface Application {
  id: string;
  job_id: string;
  candidate_id: string;
  candidate?: Candidate;
  job_title?: string;
  stage: ApplicationStage;
  score?: number;
  flags: string[];
  created_at: string;
  updated_at: string;
}

export type RoundType = "MCQ" | "Coding" | "Tech1" | "Tech2" | "HR";
export type RoundStatus = "Pending" | "InProgress" | "Submitted" | "Passed" | "Failed";

export interface Round {
  id: string;
  application_id: string;
  type: RoundType;
  status: RoundStatus;
  score?: number;
  feedback?: string;
  evaluator?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

// MCQ
export interface MCQQuestion {
  id: number;
  prompt: string;
  options: string[];
  // correct_index is intentionally NOT present on candidate-facing payloads
}

export interface MCQTest {
  round_id: string;
  application_id: string;
  job_title: string;
  duration_seconds: number;
  questions: MCQQuestion[];
}

export interface MCQResponse {
  question_id: number;
  selected_index: number;
}

export interface MCQResult {
  round_id: string;
  total: number;
  correct: number;
  score: number; // 0-100
  passed: boolean;
  feedback: string;
}

// Coding
export type CodingDifficulty = "Easy" | "Medium" | "Hard";
export type TestCaseStatus = "passed" | "failed" | "pending";

export interface CodingTestCase {
  id: number;
  input: string;
  expected: string;
  status?: TestCaseStatus;
}

// Per-language starter code map. Backend may return any subset of these keys.
// The coding page falls back to a sensible empty stub if the candidate's
// chosen language is missing.
export type CodingLanguageId = "javascript" | "python" | "java" | "cpp";

export type CodingStarterMap = Partial<Record<CodingLanguageId, string>>;

export interface CodingProblem {
  title: string;
  difficulty: CodingDifficulty;
  description: string;
  /** Either a single legacy starter string OR a language → starter map. */
  starter_code: string | CodingStarterMap;
  language: string;
  test_cases: CodingTestCase[];
  /** Optional per-language function signature, shown in the test-cases pane. */
  signatures?: Partial<Record<CodingLanguageId, string>>;
}

export interface CodingTest {
  round_id: string;
  application_id: string;
  job_title: string;
  duration_seconds: number;
  problem: CodingProblem;
}

export interface CodingSubmission {
  code: string;
  language: string;
}

export interface CodingResult {
  round_id: string;
  passed_count: number;
  total: number;
  score: number;
  passed: boolean;
  feedback: string;
  test_results: CodingTestCase[];
}

// Assets
export type AssetType = "Laptop" | "Mouse" | "Keyboard" | "Monitor" | "Headset";
export type AssetStatusApi = "Available" | "Assigned" | "Repair" | "Retired";

export interface Asset {
  id: string;
  type: AssetType;
  serial: string;
  brand_model: string;
  status: AssetStatusApi;
  assigned_to?: string;
  assigned_to_name?: string;
  purchase_date: string; // ISO or dd/mm/yyyy
}

export interface AssetSummary {
  type: AssetType;
  available: number;
  total: number;
}

export interface AssetAssignmentRequest {
  asset_id: string;
  candidate_id: string;
}

// Dashboard summary
export interface DashboardSummary {
  active_jobs: number;
  candidates_in_pipeline: number;
  hires_this_month: number;
  avg_days_to_hire: number;
  pipeline_counts: Record<ApplicationStage, number>;
}

// Generic union for any test the portal might fetch
export type RoundTest = MCQTest | CodingTest;
