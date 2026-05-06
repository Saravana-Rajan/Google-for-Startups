// Mock data for HireJays frontend skeleton.
// All names, salaries, and locations are India-flavored.
//
// `USE_MOCK` is the global fallback flag. Pages should call `useJobs()` etc.
// first; if the query errors with `ApiError(status: 0)` (network down), the
// page renders this mock data plus a small "API unreachable" banner.

import type {
  Asset as ApiAsset,
  AssetSummary as ApiAssetSummary,
  Candidate as ApiCandidate,
  DashboardSummary,
  Job as ApiJob,
} from "./types";

export const USE_MOCK: boolean =
  (typeof process !== "undefined" &&
    process.env.NEXT_PUBLIC_USE_MOCK === "true") ||
  false;

export type PipelineStage =
  | "Sourced"
  | "MCQ"
  | "Coding"
  | "Tech1"
  | "Tech2"
  | "HR"
  | "Offered"
  | "Hired";

export const PIPELINE_STAGES: PipelineStage[] = [
  "Sourced",
  "MCQ",
  "Coding",
  "Tech1",
  "Tech2",
  "HR",
  "Offered",
  "Hired",
];

export const pipelineCounts: Record<PipelineStage, number> = {
  Sourced: 47,
  MCQ: 28,
  Coding: 14,
  Tech1: 8,
  Tech2: 4,
  HR: 3,
  Offered: 2,
  Hired: 1,
};

export const overviewMetrics = [
  { label: "Active Jobs", value: 7, delta: "+2 this week", trend: "up" as const },
  { label: "Candidates in Pipeline", value: 107, delta: "+18 this week", trend: "up" as const },
  { label: "Hires This Month", value: 4, delta: "+1 vs last month", trend: "up" as const },
  { label: "Avg Days-to-Hire", value: 18, delta: "−3 days", trend: "down" as const },
];

export type AgentName =
  | "HireJays"
  | "Sourcer"
  | "Resume Scorer"
  | "MCQ Generator"
  | "Cheat Detector"
  | "Coding Evaluator"
  | "Tech Interviewer"
  | "HR Interviewer"
  | "Offer Generator"
  | "Onboarding"
  | "Asset Manager"
  | "Bank KYC"
  | "Doc Verifier"
  | "Scheduler"
  | "Notifier";

export const agentColors: Record<AgentName, string> = {
  "HireJays": "bg-indigo-500",
  "Sourcer": "bg-sky-500",
  "Resume Scorer": "bg-violet-500",
  "MCQ Generator": "bg-fuchsia-500",
  "Cheat Detector": "bg-rose-500",
  "Coding Evaluator": "bg-emerald-500",
  "Tech Interviewer": "bg-cyan-500",
  "HR Interviewer": "bg-pink-500",
  "Offer Generator": "bg-amber-500",
  "Onboarding": "bg-lime-500",
  "Asset Manager": "bg-orange-500",
  "Bank KYC": "bg-teal-500",
  "Doc Verifier": "bg-blue-500",
  "Scheduler": "bg-purple-500",
  "Notifier": "bg-slate-500",
};

export interface ActivityItem {
  id: string;
  agent: AgentName;
  message: string;
  timestamp: string; // human readable
}

export const recentActivity: ActivityItem[] = [
  { id: "a1", agent: "HireJays", message: "Scored 5 new resumes for Senior Backend Engineer", timestamp: "2 min ago" },
  { id: "a2", agent: "Cheat Detector", message: "Flagged candidate #122 (Rohit Verma) for tab-switching during MCQ", timestamp: "12 min ago" },
  { id: "a3", agent: "Sourcer", message: "Pulled 14 candidates from Naukri for Full-Stack Developer role", timestamp: "28 min ago" },
  { id: "a4", agent: "Coding Evaluator", message: "Auto-graded Karthik Iyer's coding test — 87/100", timestamp: "44 min ago" },
  { id: "a5", agent: "Scheduler", message: "Arjun (Tech-1) booked for Karthik Iyer at 11:00 IST tomorrow", timestamp: "1 hr ago" },
  { id: "a6", agent: "Offer Generator", message: "Drafted offer letter for Anjali Reddy at ₹18.5 LPA", timestamp: "2 hr ago" },
  { id: "a7", agent: "Asset Manager", message: "Reserved MacBook Pro M3 + Logitech MX Master for Anjali Reddy", timestamp: "2 hr ago" },
  { id: "a8", agent: "Bank KYC", message: "Verified Rahul Mehta's bank passbook against PAN — match", timestamp: "3 hr ago" },
  { id: "a9", agent: "HR Interviewer", message: "Ananya completed HR round with Kavya Iyer — recommend hire", timestamp: "4 hr ago" },
  { id: "a10", agent: "Notifier", message: "Sent WhatsApp reminder to 3 candidates for upcoming Tech-2 rounds", timestamp: "5 hr ago" },
];

// ---------------------------------------------------------------------------
// Interview personas — the three named AI interviewers featured on landing
// and inside the recruiter activity feed. These are NOT the same as the
// orchestration AgentName roles above; these are the human-facing identities.
// ---------------------------------------------------------------------------
export interface InterviewerPersona {
  id: "arjun" | "vikram" | "ananya";
  name: string;
  role: string;
  tagline: string;
  evaluates: string[];
  // Used as the avatar background ring; Tailwind class.
  ring: string;
  // Used inside the avatar circle.
  initial: string;
  // Stops along the brand gradient — `from-` and `to-` Tailwind classes.
  gradientFrom: string;
  gradientTo: string;
}

export const interviewerPersonas: InterviewerPersona[] = [
  {
    id: "arjun",
    name: "Arjun",
    role: "Tech Interviewer · Round 1",
    tagline: "Goes deep on fundamentals — clean code, clear thinking.",
    evaluates: [
      "Data structures, algorithms, complexity",
      "Language fluency and idiomatic style",
      "Live debugging and code-reading",
    ],
    // Arjun — anchors at the brand color (#1447e6 → primary-700/800) so the
    // first persona reads as "the brand". Pairs with deeper indigo for depth.
    ring: "ring-blue-300/60 dark:ring-blue-500/40",
    initial: "A",
    gradientFrom: "from-blue-700",
    gradientTo: "to-indigo-700",
  },
  {
    id: "vikram",
    name: "Vikram",
    role: "Tech Interviewer · Round 2",
    tagline: "Systems thinker — scales, trade-offs, real-world failure modes.",
    evaluates: [
      "Distributed systems, scaling, reliability",
      "Architecture trade-offs and design judgement",
      "Production debugging and operational maturity",
    ],
    // Vikram — cool teal/cyan complement to the brand blue.
    ring: "ring-teal-300/60 dark:ring-teal-500/40",
    initial: "V",
    gradientFrom: "from-teal-600",
    gradientTo: "to-sky-500",
  },
  {
    id: "ananya",
    name: "Ananya",
    role: "HR & Salary Negotiator",
    tagline: "Calm, sharp, fair — closes offers candidates actually accept.",
    evaluates: [
      "Motivation, culture fit, growth signals",
      "Comp expectations vs. market data",
      "Notice period, offer logistics, soft-close",
    ],
    // Ananya — warm amber/orange that matches the new brand accent.
    ring: "ring-amber-300/60 dark:ring-amber-500/40",
    initial: "A",
    gradientFrom: "from-amber-500",
    gradientTo: "to-orange-500",
  },
];

export type JobStatus = "Open" | "Paused" | "Closed" | "Draft";

export interface Job {
  id: string;
  title: string;
  company: string;
  location: string;
  experience: string;
  salaryLpa: string;
  status: JobStatus;
  applicants: number;
  openedOn: string; // dd/mm/yyyy
  refinedJD: string;
}

export const jobs: Job[] = [
  {
    id: "JOB-1042",
    title: "Senior Backend Engineer",
    company: "Acme Tech Bangalore",
    location: "Bengaluru (Hybrid)",
    experience: "4–7 years",
    salaryLpa: "₹22–32 LPA",
    status: "Open",
    applicants: 47,
    openedOn: "12/04/2026",
    refinedJD: `# Senior Backend Engineer — Acme Tech Bangalore

## About the role
We are looking for a Senior Backend Engineer to own and scale our payments platform that processes ₹400+ Cr in monthly UPI volume.

## What you will do
- Design and build idempotent, fault-tolerant microservices in Go or Python.
- Own the payments reconciliation pipeline end-to-end (Kafka, Postgres, Redis).
- Mentor 2–3 mid-level engineers and run weekly architecture reviews.
- Partner with Compliance to keep us PCI-DSS and RBI compliant.

## Must-have
- 4+ years building production backend systems at scale.
- Strong CS fundamentals — distributed systems, concurrency, databases.
- Production experience with Go, Python, or Java.
- Hands-on with PostgreSQL, Redis, and a message broker (Kafka/RabbitMQ).

## Nice-to-have
- Fintech or payments domain exposure.
- Experience with AWS/GCP and Terraform.
- Open source contributions.

## Compensation
₹22–32 LPA fixed + ₹3–5 LPA variable + ESOPs.`,
  },
  {
    id: "JOB-1041",
    title: "Full-Stack Developer",
    company: "Acme Tech Bangalore",
    location: "Bengaluru (Onsite)",
    experience: "2–4 years",
    salaryLpa: "₹14–20 LPA",
    status: "Open",
    applicants: 33,
    openedOn: "08/04/2026",
    refinedJD: "Full-stack developer — React + Node + Postgres. Build features end-to-end across our recruiter dashboard.",
  },
  {
    id: "JOB-1040",
    title: "ML Engineer (NLP)",
    company: "Wipro",
    location: "Pune (Hybrid)",
    experience: "3–6 years",
    salaryLpa: "₹18–28 LPA",
    status: "Open",
    applicants: 19,
    openedOn: "02/04/2026",
    refinedJD: "Build NLP pipelines for resume parsing and JD enrichment using transformer models.",
  },
  {
    id: "JOB-1039",
    title: "DevOps Engineer",
    company: "Flipkart",
    location: "Bengaluru (Hybrid)",
    experience: "3–5 years",
    salaryLpa: "₹16–24 LPA",
    status: "Paused",
    applicants: 22,
    openedOn: "20/03/2026",
    refinedJD: "Own the Kubernetes platform powering 200+ microservices.",
  },
  {
    id: "JOB-1038",
    title: "QA Automation Lead",
    company: "Acme Tech Bangalore",
    location: "Remote (India)",
    experience: "5–8 years",
    salaryLpa: "₹20–28 LPA",
    status: "Open",
    applicants: 11,
    openedOn: "15/03/2026",
    refinedJD: "Lead test automation strategy across web and mobile.",
  },
  {
    id: "JOB-1037",
    title: "Product Designer",
    company: "Flipkart",
    location: "Bengaluru (Onsite)",
    experience: "2–4 years",
    salaryLpa: "₹15–22 LPA",
    status: "Closed",
    applicants: 56,
    openedOn: "01/03/2026",
    refinedJD: "Design delightful experiences for our seller dashboard.",
  },
  {
    id: "JOB-1036",
    title: "Data Engineer",
    company: "Wipro",
    location: "Hyderabad (Hybrid)",
    experience: "3–5 years",
    salaryLpa: "₹14–20 LPA",
    status: "Draft",
    applicants: 0,
    openedOn: "—",
    refinedJD: "Build batch + streaming data pipelines on GCP.",
  },
];

export type CandidateStatus = PipelineStage | "Rejected" | "Withdrawn";

export interface Candidate {
  id: string;
  name: string;
  email: string;
  phone: string;
  source: "Naukri" | "LinkedIn" | "Referral" | "Internal" | "Career Site";
  jobId: string;
  jobTitle: string;
  score: number; // 0-100
  status: CandidateStatus;
  experienceYears: number;
  expectedLpa: number;
  currentCompany: string;
  location: string;
  appliedOn: string;
  resumeSummary: string;
  flags?: string[];
}

export const candidates: Candidate[] = [
  {
    id: "CAND-201",
    name: "Karthik Iyer",
    email: "karthik.iyer@gmail.com",
    phone: "+91 98201 45612",
    source: "LinkedIn",
    jobId: "JOB-1042",
    jobTitle: "Senior Backend Engineer",
    score: 91,
    status: "Tech2",
    experienceYears: 6,
    expectedLpa: 28,
    currentCompany: "Razorpay",
    location: "Bengaluru",
    appliedOn: "16/04/2026",
    resumeSummary:
      "6 yrs Go + Python backend at Razorpay. Built UPI mandates platform handling 12M req/day. IIT Madras CS '19. AWS certified.",
  },
  {
    id: "CAND-202",
    name: "Rahul Khanna",
    email: "rahul.khanna@outlook.com",
    phone: "+91 99887 21034",
    source: "Naukri",
    jobId: "JOB-1042",
    jobTitle: "Senior Backend Engineer",
    score: 84,
    status: "Tech1",
    experienceYears: 5,
    expectedLpa: 24,
    currentCompany: "Swiggy",
    location: "Bengaluru",
    appliedOn: "18/04/2026",
    resumeSummary:
      "5 yrs Java/Kotlin at Swiggy. Owned restaurant onboarding service (10K+ restaurants). NIT Trichy '20.",
  },
  {
    id: "CAND-203",
    name: "Anjali Reddy",
    email: "anjali.reddy@gmail.com",
    phone: "+91 97654 33210",
    source: "Referral",
    jobId: "JOB-1041",
    jobTitle: "Full-Stack Developer",
    score: 88,
    status: "Offered",
    experienceYears: 3,
    expectedLpa: 18.5,
    currentCompany: "Zerodha",
    location: "Hyderabad",
    appliedOn: "10/04/2026",
    resumeSummary:
      "3 yrs React + Node at Zerodha. Built Kite mobile web. BITS Pilani '22. Active OSS contributor (12K stars on a charting lib).",
  },
  {
    id: "CAND-204",
    name: "Rahul Mehta",
    email: "rahul.mehta@yahoo.in",
    phone: "+91 90123 87654",
    source: "Naukri",
    jobId: "JOB-1040",
    jobTitle: "ML Engineer (NLP)",
    score: 76,
    status: "Coding",
    experienceYears: 4,
    expectedLpa: 22,
    currentCompany: "Mu Sigma",
    location: "Pune",
    appliedOn: "11/04/2026",
    resumeSummary:
      "4 yrs ML at Mu Sigma. Fine-tuned BERT for legal contract NER (98% F1). MS in DS, IIIT Hyderabad.",
  },
  {
    id: "CAND-205",
    name: "Kavya Iyer",
    email: "kavya.iyer@gmail.com",
    phone: "+91 96321 78900",
    source: "LinkedIn",
    jobId: "JOB-1038",
    jobTitle: "QA Automation Lead",
    score: 82,
    status: "HR",
    experienceYears: 7,
    expectedLpa: 26,
    currentCompany: "Freshworks",
    location: "Chennai",
    appliedOn: "08/04/2026",
    resumeSummary:
      "7 yrs QA automation lead at Freshworks. Owns Cypress + Appium framework, 12K tests, 94% pass rate.",
  },
  {
    id: "CAND-206",
    name: "Aditya Nair",
    email: "aditya.nair@gmail.com",
    phone: "+91 91234 56789",
    source: "Career Site",
    jobId: "JOB-1042",
    jobTitle: "Senior Backend Engineer",
    score: 71,
    status: "MCQ",
    experienceYears: 4,
    expectedLpa: 20,
    currentCompany: "TCS",
    location: "Kochi",
    appliedOn: "20/04/2026",
    resumeSummary: "4 yrs Java at TCS. Migrated monolith to microservices for a banking client.",
  },
  {
    id: "CAND-207",
    name: "Sneha Patel",
    email: "sneha.patel@hotmail.com",
    phone: "+91 90909 12121",
    source: "Naukri",
    jobId: "JOB-1041",
    jobTitle: "Full-Stack Developer",
    score: 79,
    status: "Coding",
    experienceYears: 2,
    expectedLpa: 14,
    currentCompany: "Postman",
    location: "Bengaluru",
    appliedOn: "14/04/2026",
    resumeSummary: "2 yrs full-stack at Postman. Shipped collection-runner improvements used by 25M devs.",
  },
  {
    id: "CAND-208",
    name: "Karan Desai",
    email: "karan.desai@gmail.com",
    phone: "+91 98700 11223",
    source: "Referral",
    jobId: "JOB-1042",
    jobTitle: "Senior Backend Engineer",
    score: 58,
    status: "Sourced",
    experienceYears: 3,
    expectedLpa: 16,
    currentCompany: "Infosys",
    location: "Mysuru",
    appliedOn: "21/04/2026",
    resumeSummary: "3 yrs at Infosys, primarily Spring Boot. Looking for product company exposure.",
    flags: ["Below experience bar"],
  },
  {
    id: "CAND-209",
    name: "Ishita Banerjee",
    email: "ishita.b@gmail.com",
    phone: "+91 89012 34567",
    source: "LinkedIn",
    jobId: "JOB-1040",
    jobTitle: "ML Engineer (NLP)",
    score: 89,
    status: "Tech1",
    experienceYears: 4,
    expectedLpa: 25,
    currentCompany: "Glance",
    location: "Bengaluru",
    appliedOn: "09/04/2026",
    resumeSummary: "4 yrs ML at Glance. Built recommendation system serving 200M lockscreens daily.",
  },
  {
    id: "CAND-210",
    name: "Rohit Verma",
    email: "rohit.verma@gmail.com",
    phone: "+91 81234 67890",
    source: "Naukri",
    jobId: "JOB-1042",
    jobTitle: "Senior Backend Engineer",
    score: 42,
    status: "Rejected",
    experienceYears: 2,
    expectedLpa: 12,
    currentCompany: "Cognizant",
    location: "Chennai",
    appliedOn: "17/04/2026",
    resumeSummary: "2 yrs at Cognizant. Limited production experience.",
    flags: ["Cheat Detector: tab-switched 14× during MCQ", "Below experience bar"],
  },
];

// Round results for the candidate detail page
export interface RoundResult {
  round: "MCQ" | "Coding" | "Tech1" | "Tech2" | "HR";
  date: string;
  score?: number;
  status: "Passed" | "Failed" | "Pending" | "In Progress";
  feedback: string;
  evaluator: AgentName | string;
}

export const sampleRoundResults: Record<string, RoundResult[]> = {
  "CAND-201": [
    {
      round: "MCQ",
      date: "17/04/2026",
      score: 26,
      status: "Passed",
      feedback: "26/30. Strong on systems design and concurrency. Missed 2 SQL questions.",
      evaluator: "MCQ Generator",
    },
    {
      round: "Coding",
      date: "19/04/2026",
      score: 92,
      status: "Passed",
      feedback: "Solved both problems. Clean idiomatic Go. All 12 test cases passing including edge cases.",
      evaluator: "Coding Evaluator",
    },
    {
      round: "Tech1",
      date: "22/04/2026",
      score: 88,
      status: "Passed",
      feedback: "Excellent system design discussion on UPI mandates. Strong fundamentals. Slight gap on Kafka exactly-once semantics.",
      evaluator: "Tech Interviewer",
    },
    {
      round: "Tech2",
      date: "—",
      status: "Pending",
      feedback: "Scheduled with VP of Engineering on 28/04/2026 at 14:00 IST.",
      evaluator: "Scheduler",
    },
  ],
};

// Assets
export type AssetType = "Laptop" | "Mouse" | "Keyboard" | "Monitor" | "Headset";
export type AssetStatus = "Available" | "Assigned" | "Repair" | "Retired";

export interface Asset {
  id: string;
  type: AssetType;
  serial: string;
  brandModel: string;
  status: AssetStatus;
  assignedTo?: string;
  purchaseDate: string;
}

export const assetSummary = [
  { type: "Laptop" as AssetType, available: 12, total: 18 },
  { type: "Mouse" as AssetType, available: 30, total: 45 },
  { type: "Keyboard" as AssetType, available: 25, total: 40 },
  { type: "Monitor" as AssetType, available: 8, total: 22 },
  { type: "Headset" as AssetType, available: 17, total: 28 },
];

export const assets: Asset[] = [
  { id: "AST-001", type: "Laptop", serial: "MBP14-2024-001", brandModel: "MacBook Pro 14\" M3 Pro", status: "Available", purchaseDate: "10/01/2026" },
  { id: "AST-002", type: "Laptop", serial: "MBP14-2024-002", brandModel: "MacBook Pro 14\" M3 Pro", status: "Assigned", assignedTo: "Anjali Reddy", purchaseDate: "10/01/2026" },
  { id: "AST-003", type: "Laptop", serial: "DELL-XPS-15-031", brandModel: "Dell XPS 15 9530", status: "Available", purchaseDate: "12/02/2026" },
  { id: "AST-004", type: "Laptop", serial: "TPX1C-G11-019", brandModel: "ThinkPad X1 Carbon Gen 11", status: "Repair", purchaseDate: "20/11/2025" },
  { id: "AST-005", type: "Mouse", serial: "MX3S-2024-118", brandModel: "Logitech MX Master 3S", status: "Assigned", assignedTo: "Anjali Reddy", purchaseDate: "10/01/2026" },
  { id: "AST-006", type: "Mouse", serial: "MX3S-2024-119", brandModel: "Logitech MX Master 3S", status: "Available", purchaseDate: "10/01/2026" },
  { id: "AST-007", type: "Keyboard", serial: "MX-KEYS-S-244", brandModel: "Logitech MX Keys S", status: "Available", purchaseDate: "10/01/2026" },
  { id: "AST-008", type: "Keyboard", serial: "KEY-K2-PRO-118", brandModel: "Keychron K2 Pro", status: "Assigned", assignedTo: "Karthik Iyer", purchaseDate: "05/12/2025" },
  { id: "AST-009", type: "Monitor", serial: "DELL-U2723-091", brandModel: "Dell UltraSharp U2723QE 27\"", status: "Available", purchaseDate: "18/02/2026" },
  { id: "AST-010", type: "Monitor", serial: "LG-27UP850-022", brandModel: "LG UltraFine 27UP850", status: "Assigned", assignedTo: "Rahul Khanna", purchaseDate: "01/02/2026" },
  { id: "AST-011", type: "Headset", serial: "SONY-WH1000XM5-12", brandModel: "Sony WH-1000XM5", status: "Available", purchaseDate: "11/03/2026" },
  { id: "AST-012", type: "Headset", serial: "JABRA-EVOLVE2-77-008", brandModel: "Jabra Evolve2 75", status: "Assigned", assignedTo: "Kavya Iyer", purchaseDate: "20/02/2026" },
];

// Candidate portal — current applicant context (mock — would come from auth).
// Note: candidate name deliberately avoids the AI interviewer persona names
// (Arjun / Vikram / Ananya) to keep the demo unambiguous.
export const currentCandidate = {
  id: "CAND-201",
  name: "Karthik Iyer",
  email: "karthik.iyer@gmail.com",
  appliedFor: "Senior Backend Engineer @ Acme Tech Bangalore",
  currentStage: "Tech2" as PipelineStage,
  pastResults: [
    { round: "MCQ" as const, score: 26, total: 30, status: "Passed" as const, evaluator: "MCQ Generator" },
    { round: "Coding" as const, score: 92, total: 100, status: "Passed" as const, evaluator: "Coding Evaluator" },
    { round: "Tech1" as const, score: 88, total: 100, status: "Passed" as const, evaluator: "Arjun" },
  ],
  actionItems: [
    { id: "act-1", title: "Confirm Tech-2 interview slot with Vikram", due: "by 6:00 PM today", urgent: true },
    { id: "act-2", title: "Upload your latest payslip", due: "before 30/04/2026", urgent: false },
  ],
  upcomingEvents: [
    {
      id: "evt-1",
      title: "Tech-2 with Vikram (AI Interviewer)",
      when: "28/04/2026, 14:00 IST",
      mode: "Google Meet",
    },
  ],
};

// MCQ test mock
export interface MCQQuestion {
  id: number;
  prompt: string;
  options: string[];
  correctIndex: number; // hidden from UI normally
}

export const mcqQuestions: MCQQuestion[] = Array.from({ length: 30 }, (_, i) => ({
  id: i + 1,
  prompt:
    [
      "Which of the following is NOT a property of ACID transactions?",
      "What is the time complexity of inserting into a balanced BST?",
      "In Go, what does the `defer` keyword do?",
      "Which HTTP status code indicates a server error?",
      "What is the purpose of a database index?",
      "Which of these is a NoSQL database?",
      "What does CAP theorem stand for?",
      "Which sorting algorithm has the best average case?",
      "What is a microservice?",
      "Which command lists running containers in Docker?",
    ][i % 10],
  options: [
    ["Atomicity", "Consistency", "Isolation", "Optimization"],
    ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
    ["Skips a function", "Schedules a function call after current returns", "Defines a goroutine", "Imports a package"],
    ["200", "301", "404", "500"],
    ["Encryption", "Faster lookups", "Backups", "Compression"],
    ["MySQL", "MongoDB", "PostgreSQL", "Oracle"],
    ["Consistency, Availability, Partition tolerance", "Cache, API, Persistence", "Compute, Auth, Pipeline", "None"],
    ["Bubble sort", "Merge sort", "Selection sort", "Insertion sort"],
    ["A small UI widget", "An independently deployable service", "A database table", "A CSS framework"],
    ["docker run", "docker ps", "docker build", "docker image"],
  ][i % 10],
  correctIndex: [3, 1, 1, 3, 1, 1, 0, 1, 1, 1][i % 10],
}));

// Coding test mock
export type CodingLanguage = "javascript" | "python" | "java" | "cpp";

export const codingStarterByLanguage: Record<CodingLanguage, string> = {
  javascript: `function twoSum(nums, target) {
  // Write your code here
}
`,
  python: `def two_sum(nums, target):
    """Return the indices of the two numbers that add up to target."""
    # Write your code here
    pass
`,
  java: `class Solution {
    public int[] twoSum(int[] nums, int target) {
        // Write your code here
        return new int[]{};
    }
}
`,
  cpp: `#include <vector>
using namespace std;

class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        // Write your code here
        return {};
    }
};
`,
};

// Per-language signature shown in the test-cases panel so candidates know
// what their function should be called and what shape it returns.
export const codingSignatureByLanguage: Record<CodingLanguage, string> = {
  javascript: "function twoSum(nums: number[], target: number): number[]",
  python: "def two_sum(nums: list[int], target: int) -> list[int]",
  java: "public int[] twoSum(int[] nums, int target)",
  cpp: "vector<int> twoSum(vector<int>& nums, int target)",
};

export const codingProblem = {
  title: "Two Sum",
  difficulty: "Easy" as const,
  description: `Given an array of integers \`nums\` and an integer \`target\`, return the indices of the two numbers such that they add up to target.

You may assume that each input would have exactly one solution, and you may not use the same element twice.

You can return the answer in any order.

**Example 1**
\`\`\`
Input:  nums = [2, 7, 11, 15], target = 9
Output: [0, 1]
Explanation: Because nums[0] + nums[1] == 9, we return [0, 1].
\`\`\`

**Example 2**
\`\`\`
Input:  nums = [3, 2, 4], target = 6
Output: [1, 2]
\`\`\`

**Constraints**
- 2 <= nums.length <= 10^4
- -10^9 <= nums[i] <= 10^9
- -10^9 <= target <= 10^9`,
  // Default starter — kept for back-compat with anything still reading the
  // legacy `starterCode` string. New code should consume `starter_code`.
  starterCode: codingStarterByLanguage.javascript,
  // Per-language starter map matching the spec the coding page expects.
  starter_code: codingStarterByLanguage,
  testCases: [
    { id: 1, input: "nums = [2,7,11,15], target = 9", expected: "[0,1]", status: "passed" as const },
    { id: 2, input: "nums = [3,2,4], target = 6", expected: "[1,2]", status: "passed" as const },
    { id: 3, input: "nums = [3,3], target = 6", expected: "[0,1]", status: "failed" as const },
    { id: 4, input: "nums = [-1,-2,-3,-4,-5], target = -8", expected: "[2,4]", status: "pending" as const },
  ],
};

// ---------------------------------------------------------------------------
// Tech interview mock — pre-populated transcript for the candidate-side
// `tech-interview` page. Demoes Round 3 with Arjun (Senior Backend Engineer
// persona) covering Python fundamentals: GIL, multiprocessing, async/await,
// and FastAPI memory leak debugging.
// ---------------------------------------------------------------------------
export type InterviewSpeaker = "arjun" | "candidate";

export interface InterviewTurn {
  id: string;
  speaker: InterviewSpeaker;
  /** Display name shown in the transcript card header. */
  speakerName: string;
  /** mm:ss elapsed offset from the start of the interview. */
  timestamp: string;
  text: string;
}

export const mockTechInterviewSession = {
  interviewer: {
    id: "arjun" as const,
    name: "Arjun",
    role: "Senior Backend Engineer",
    location: "India",
    initial: "A",
  },
  candidate: {
    id: "CAND-201",
    name: "Karthik Iyer",
    initial: "K",
  },
  durationSeconds: 45 * 60,
  topic: "Python fundamentals — concurrency, async, and production debugging",
  turns: [
    {
      id: "t1",
      speaker: "arjun",
      speakerName: "Arjun",
      timestamp: "00:08",
      text: "Hi Karthik! Welcome to the technical round. Let's start with: walk me through how Python's GIL affects multi-threaded performance.",
    },
    {
      id: "t2",
      speaker: "candidate",
      speakerName: "You",
      timestamp: "00:32",
      text: "The GIL — Global Interpreter Lock — prevents true parallelism on CPU-bound tasks because only one thread executes Python bytecode at a time. So even on a 16-core machine, a pure-Python compute loop on multiple threads won't go faster than one. It's released around I/O though, so threading still helps for I/O-bound work like HTTP requests or DB calls.",
    },
    {
      id: "t3",
      speaker: "arjun",
      speakerName: "Arjun",
      timestamp: "01:14",
      text: "Good. So when would you reach for multiprocessing instead of threading?",
    },
    {
      id: "t4",
      speaker: "candidate",
      speakerName: "You",
      timestamp: "01:28",
      text: "For CPU-bound work like image processing, numerical computation, or any heavy NumPy/Pandas pipeline that isn't already releasing the GIL. Each process has its own interpreter, so they bypass the GIL — at the cost of higher memory and slower IPC.",
    },
    {
      id: "t5",
      speaker: "arjun",
      speakerName: "Arjun",
      timestamp: "02:05",
      text: "Right. Now — explain how async/await actually works under the hood.",
    },
    {
      id: "t6",
      speaker: "candidate",
      speakerName: "You",
      timestamp: "02:21",
      text: "It's based on coroutines and an event loop. async def returns a coroutine object — it doesn't run until awaited. The event loop drives a queue of tasks; when a task awaits something I/O-bound, control yields back to the loop and another ready task gets picked up. Under the hood it's cooperative multitasking using Python generators and the send/throw protocol.",
    },
    {
      id: "t7",
      speaker: "arjun",
      speakerName: "Arjun",
      timestamp: "03:10",
      text: "Nice. Last question: how would you debug a memory leak in a long-running FastAPI service?",
    },
  ] as InterviewTurn[],
  liveMetrics: {
    communicationClarity: 8.4,
    technicalDepth: 7.8,
    faceVisible: 92,
    eyeContact: 88,
  },
};

// Documents
export type DocStatus = "not_uploaded" | "uploaded" | "verified" | "failed";

export interface DocSlot {
  id: string;
  label: string;
  description: string;
  required: boolean;
  status: DocStatus;
  failureReason?: string;
}

export const documents: DocSlot[] = [
  { id: "aadhar", label: "Aadhar Card", description: "Front + back, JPG/PDF, max 5MB", required: true, status: "verified" },
  { id: "pan", label: "PAN Card", description: "Clear photo, JPG/PDF", required: true, status: "verified" },
  { id: "passbook", label: "Bank Passbook", description: "First page with account number visible", required: true, status: "uploaded" },
  { id: "cheque", label: "Cancelled Cheque", description: "Write 'CANCELLED' across the front", required: true, status: "failed", failureReason: "Account number not legible. Please re-upload." },
  { id: "photo", label: "Passport-size Photo", description: "Recent, white background, JPG", required: true, status: "not_uploaded" },
];

// ---------------------------------------------------------------------------
// Adapters: turn the legacy mock shapes above into the API-shaped types so
// pages can render a consistent UI whether the data came from `/api/jobs` or
// from this fallback file.
// ---------------------------------------------------------------------------

function parseSalary(s: string): { min: number; max: number } {
  // "₹22–32 LPA" → {min: 22, max: 32}
  const m = s.match(/(\d+(?:\.\d+)?)\D+(\d+(?:\.\d+)?)/);
  if (!m) return { min: 0, max: 0 };
  return { min: Number(m[1]), max: Number(m[2]) };
}

function parseExperience(s: string): { min: number; max: number } {
  const m = s.match(/(\d+)\D+(\d+)/);
  if (!m) return { min: 0, max: 0 };
  return { min: Number(m[1]), max: Number(m[2]) };
}

export function mockJobsAsApi(): ApiJob[] {
  return jobs.map<ApiJob>((j) => {
    const sal = parseSalary(j.salaryLpa);
    const exp = parseExperience(j.experience);
    return {
      id: j.id,
      title: j.title,
      role: j.title,
      experience_years_min: exp.min,
      experience_years_max: exp.max,
      location: j.location,
      employment_type: "Full-time",
      remote_policy: j.location.toLowerCase().includes("remote")
        ? "Remote"
        : j.location.toLowerCase().includes("hybrid")
        ? "Hybrid"
        : "Onsite",
      salary_min_lpa: sal.min,
      salary_max_lpa: sal.max,
      required_skills: [],
      preferred_skills: [],
      description: j.refinedJD,
      refined_jd: {
        title: j.title,
        summary: j.refinedJD.split("\n").slice(0, 3).join(" ").slice(0, 280),
        responsibilities: [],
        must_have: [],
        nice_to_have: [],
        compensation: j.salaryLpa,
        raw_markdown: j.refinedJD,
      },
      status:
        j.status === "Open"
          ? "open"
          : j.status === "Paused"
          ? "paused"
          : j.status === "Closed"
          ? "closed"
          : "draft",
      candidate_count: j.applicants,
      company: j.company,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
  });
}

export function mockCandidatesAsApi(jobId?: string): ApiCandidate[] {
  return candidates
    .filter((c) => !jobId || c.jobId === jobId)
    .map<ApiCandidate>((c) => ({
      id: c.id,
      name: c.name,
      email: c.email,
      phone: c.phone,
      source: c.source,
      current_company: c.currentCompany,
      current_location: c.location,
      experience_years: c.experienceYears,
      expected_lpa: c.expectedLpa,
      resume_summary: c.resumeSummary,
      skills: [],
      created_at: new Date().toISOString(),
    }));
}

export function mockAssetsAsApi(): ApiAsset[] {
  return assets.map<ApiAsset>((a) => ({
    id: a.id,
    type: a.type,
    serial: a.serial,
    brand_model: a.brandModel,
    status: a.status,
    assigned_to_name: a.assignedTo,
    purchase_date: a.purchaseDate,
  }));
}

export function mockAssetSummaryAsApi(): ApiAssetSummary[] {
  return assetSummary.map((s) => ({
    type: s.type,
    available: s.available,
    total: s.total,
  }));
}

export function mockDashboardSummary(): DashboardSummary {
  return {
    active_jobs: jobs.filter((j) => j.status === "Open").length,
    candidates_in_pipeline: candidates.length,
    hires_this_month: 4,
    avg_days_to_hire: 18,
    pipeline_counts: {
      Sourced: pipelineCounts.Sourced,
      Screened: 0,
      MCQ: pipelineCounts.MCQ,
      Coding: pipelineCounts.Coding,
      Tech1: pipelineCounts.Tech1,
      Tech2: pipelineCounts.Tech2,
      HR: pipelineCounts.HR,
      Offered: pipelineCounts.Offered,
      Hired: pipelineCounts.Hired,
      Rejected: 0,
      Withdrawn: 0,
    },
  };
}

// ---------------------------------------------------------------------------
// Extended candidate roster — used by the candidates table & filters.
// ---------------------------------------------------------------------------
const EXTRA_FIRST = [
  "Priya", "Vikram", "Ananya", "Arjun", "Kavya", "Rahul", "Neha",
  "Ravi", "Pooja", "Mohit", "Divya", "Sahil", "Tanvi", "Yash",
  "Meera", "Suresh", "Aarav", "Isha", "Vivek", "Riya",
];
const EXTRA_LAST = [
  "Sharma", "Reddy", "Iyer", "Singh", "Kumar", "Mehta", "Patel",
  "Gupta", "Nair", "Desai", "Joshi", "Khanna", "Rao", "Verma",
];
const EXTRA_COMPANIES = [
  "Razorpay", "Zerodha", "CRED", "Flipkart", "Swiggy", "Postman",
  "Freshworks", "Glance", "Acme Tech", "PhonePe", "Paytm", "Meesho",
];
const EXTRA_LOCATIONS = ["Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Pune", "Remote", "Chennai"];
const EXTRA_SOURCES: Candidate["source"][] = ["LinkedIn", "Naukri", "Referral", "Career Site", "Internal"];
const EXTRA_STATUSES: CandidateStatus[] = ["Sourced", "MCQ", "Coding", "Tech1", "Tech2", "HR", "Offered", "Rejected"];

// Build a deterministic synthetic roster of ~50 candidates so the table /
// filters / pagination feel real. Uses a simple LCG seeded by index so the
// names and scores stay stable across renders.
function rand(i: number, mod: number): number {
  return ((i * 9301 + 49297) % 233280) % mod;
}
export const extendedCandidates: Candidate[] = Array.from({ length: 50 }, (_, i) => {
  const first = EXTRA_FIRST[rand(i + 1, EXTRA_FIRST.length)];
  const last = EXTRA_LAST[rand(i + 7, EXTRA_LAST.length)];
  const job = jobs[rand(i + 3, jobs.length)];
  const status = EXTRA_STATUSES[rand(i + 11, EXTRA_STATUSES.length)];
  const score = 45 + rand(i + 17, 55);
  const exp = 1 + rand(i + 5, 9);
  const expectedLpa = 8 + rand(i + 13, 24);
  return {
    id: `CAND-3${String(i + 1).padStart(2, "0")}`,
    name: `${first} ${last}`,
    email: `${first.toLowerCase()}.${last.toLowerCase()}@gmail.com`,
    phone: `+91 9${String(80000000 + i * 12345).slice(0, 9)}`,
    source: EXTRA_SOURCES[rand(i + 19, EXTRA_SOURCES.length)],
    jobId: job.id,
    jobTitle: job.title,
    score,
    status,
    experienceYears: exp,
    expectedLpa,
    currentCompany: EXTRA_COMPANIES[rand(i + 23, EXTRA_COMPANIES.length)],
    location: EXTRA_LOCATIONS[rand(i + 29, EXTRA_LOCATIONS.length)],
    appliedOn: `${String((i % 28) + 1).padStart(2, "0")}/04/2026`,
    resumeSummary: `${exp} yrs at ${EXTRA_COMPANIES[rand(i + 23, EXTRA_COMPANIES.length)]}. Strong fundamentals, shipped multiple production systems.`,
    flags: score < 55 && rand(i, 5) === 0 ? ["Below experience bar"] : undefined,
  };
});

// All candidates (legacy 10 + 50 extended)
export const allCandidates: Candidate[] = [...candidates, ...extendedCandidates];

export function mockExtendedCandidatesAsApi(jobId?: string): ApiCandidate[] {
  return allCandidates
    .filter((c) => !jobId || c.jobId === jobId)
    .map<ApiCandidate>((c) => ({
      id: c.id,
      name: c.name,
      email: c.email,
      phone: c.phone,
      source: c.source,
      current_company: c.currentCompany,
      current_location: c.location,
      experience_years: c.experienceYears,
      expected_lpa: c.expectedLpa,
      resume_summary: c.resumeSummary,
      skills: [],
      created_at: new Date().toISOString(),
    }));
}

// ---------------------------------------------------------------------------
// Agents observability mock — used by /dashboard/agents
// ---------------------------------------------------------------------------
export type AgentStatus = "online" | "processing" | "idle";

export interface AgentMeta {
  name: AgentName;
  status: AgentStatus;
  tasksToday: number;
  avgLatencyMs: number;
  lastAction: string;
  lastActionAt: string;
  category: "Sourcing" | "Screening" | "Interview" | "Decision" | "Onboarding";
}

export const allAgents: AgentMeta[] = [
  { name: "HireJays", status: "online", tasksToday: 412, avgLatencyMs: 240, lastAction: "Orchestrated 14 agent tasks across 7 jobs", lastActionAt: "Just now", category: "Decision" },
  { name: "Sourcer", status: "processing", tasksToday: 87, avgLatencyMs: 1840, lastAction: "Pulled 14 LinkedIn profiles for SBE role", lastActionAt: "30s ago", category: "Sourcing" },
  { name: "Resume Scorer", status: "online", tasksToday: 124, avgLatencyMs: 980, lastAction: "Scored Karthik Iyer at 91/100", lastActionAt: "2m ago", category: "Screening" },
  { name: "MCQ Generator", status: "online", tasksToday: 38, avgLatencyMs: 3200, lastAction: "Generated 30-question MCQ for Aditya Nair", lastActionAt: "5m ago", category: "Screening" },
  { name: "Cheat Detector", status: "online", tasksToday: 19, avgLatencyMs: 320, lastAction: "Flagged Rohit Verma for tab-switching", lastActionAt: "12m ago", category: "Screening" },
  { name: "Coding Evaluator", status: "processing", tasksToday: 22, avgLatencyMs: 4100, lastAction: "Auto-grading Sneha Patel's submission", lastActionAt: "1m ago", category: "Screening" },
  { name: "Tech Interviewer", status: "online", tasksToday: 11, avgLatencyMs: 5800, lastAction: "Arjun completed Tech-1 with Karthik Iyer", lastActionAt: "44m ago", category: "Interview" },
  { name: "HR Interviewer", status: "online", tasksToday: 7, avgLatencyMs: 4200, lastAction: "Ananya recommended Kavya Iyer for hire", lastActionAt: "4h ago", category: "Interview" },
  { name: "Offer Generator", status: "idle", tasksToday: 4, avgLatencyMs: 2100, lastAction: "Drafted offer for Anjali Reddy at ₹18.5 LPA", lastActionAt: "2h ago", category: "Decision" },
  { name: "Onboarding", status: "idle", tasksToday: 3, avgLatencyMs: 1200, lastAction: "Initiated onboarding kit for Anjali Reddy", lastActionAt: "1h ago", category: "Onboarding" },
  { name: "Asset Manager", status: "online", tasksToday: 6, avgLatencyMs: 580, lastAction: "Reserved MacBook Pro M3 + MX Master", lastActionAt: "2h ago", category: "Onboarding" },
  { name: "Bank KYC", status: "online", tasksToday: 5, avgLatencyMs: 3400, lastAction: "Verified Rahul Mehta's bank passbook", lastActionAt: "3h ago", category: "Onboarding" },
  { name: "Doc Verifier", status: "online", tasksToday: 9, avgLatencyMs: 2200, lastAction: "Validated Aadhar+PAN match for Karthik Iyer", lastActionAt: "1h ago", category: "Onboarding" },
  { name: "Scheduler", status: "online", tasksToday: 14, avgLatencyMs: 720, lastAction: "Booked Tech-2 for Karthik Iyer at 11:00 IST", lastActionAt: "1h ago", category: "Interview" },
  { name: "Notifier", status: "online", tasksToday: 28, avgLatencyMs: 240, lastAction: "Sent WhatsApp reminders to 3 candidates", lastActionAt: "5h ago", category: "Decision" },
];

// Streaming-friendly event log — pages can simulate "live" by appending more.
export interface AgentEvent {
  id: string;
  agent: AgentName;
  to?: AgentName; // when set, event is an A2A handoff
  message: string;
  ts: string;
}

export const seedAgentEvents: AgentEvent[] = [
  { id: "ev1", agent: "Sourcer", message: "Pulled 14 candidates from LinkedIn", ts: "Just now" },
  { id: "ev2", agent: "Sourcer", to: "Resume Scorer", message: "Handed off 14 profiles for scoring", ts: "Just now" },
  { id: "ev3", agent: "Resume Scorer", message: "Scored 14 resumes — 5 above threshold", ts: "30s ago" },
  { id: "ev4", agent: "Resume Scorer", to: "MCQ Generator", message: "Triggered MCQ generation for 5 candidates", ts: "30s ago" },
  { id: "ev5", agent: "MCQ Generator", message: "Generated 30 questions for Aditya Nair", ts: "1m ago" },
  { id: "ev6", agent: "Cheat Detector", message: "Monitoring 4 active sessions", ts: "1m ago" },
  { id: "ev7", agent: "Coding Evaluator", message: "Auto-graded Karthik Iyer at 92/100", ts: "2m ago" },
  { id: "ev8", agent: "Coding Evaluator", to: "Scheduler", message: "Requested Tech-1 booking for Karthik", ts: "2m ago" },
  { id: "ev9", agent: "Scheduler", message: "Booked Arjun (Tech-1) at 11:00 IST tomorrow", ts: "2m ago" },
  { id: "ev10", agent: "Notifier", message: "Sent WhatsApp + email confirmation", ts: "3m ago" },
];

// Synthetic streamed events — used by /dashboard/agents and dashboard "Live"
export const liveEventTemplates: { agent: AgentName; to?: AgentName; message: string }[] = [
  { agent: "Sourcer", message: "Found 3 new GitHub profiles for Senior Backend Engineer" },
  { agent: "Resume Scorer", message: "Scored Priya Sharma at 84/100 — strong Python/Kafka match" },
  { agent: "MCQ Generator", to: "Notifier", message: "Triggered MCQ invite to Vikram Kumar" },
  { agent: "Cheat Detector", message: "All 4 active sessions clean" },
  { agent: "Coding Evaluator", message: "Auto-graded Tanvi Mehta — 78/100 (passed)" },
  { agent: "Tech Interviewer", message: "Arjun started Tech-1 with Aditya Nair" },
  { agent: "HR Interviewer", message: "Ananya prepared compensation discussion deck" },
  { agent: "Offer Generator", message: "Drafted offer letter for Kavya Iyer at ₹26 LPA" },
  { agent: "Asset Manager", to: "Notifier", message: "Reserved Dell XPS 15 for Anjali Reddy" },
  { agent: "Scheduler", message: "Confirmed Tech-2 slot for tomorrow 14:00 IST" },
  { agent: "Bank KYC", message: "Verified Rahul Mehta's PAN-bank match" },
  { agent: "Doc Verifier", to: "HireJays", message: "All onboarding docs verified for Anjali Reddy" },
];

// Today's queue items for the recruiter
export interface QueueItem {
  id: string;
  type: "feedback" | "offer-expiring" | "cheat-flag" | "approval";
  title: string;
  subtitle: string;
  href: string;
  urgent: boolean;
}

export const todaysQueue: QueueItem[] = [
  { id: "q1", type: "feedback", title: "3 candidates need Tech-1 feedback", subtitle: "Karthik Iyer, Rahul Khanna, Ishita Banerjee", href: "/dashboard/candidates", urgent: false },
  { id: "q2", type: "offer-expiring", title: "Anjali Reddy's offer expires tomorrow", subtitle: "₹18.5 LPA · Full-Stack Developer · Zerodha", href: "/dashboard/candidates/CAND-203", urgent: true },
  { id: "q3", type: "offer-expiring", title: "Kavya Iyer's offer expires in 3 days", subtitle: "₹26 LPA · QA Automation Lead · Freshworks", href: "/dashboard/candidates/CAND-205", urgent: false },
  { id: "q4", type: "cheat-flag", title: "Cheat-flag review for Rohit Verma", subtitle: "Tab-switched 14× during MCQ — needs human call", href: "/dashboard/candidates/CAND-210", urgent: true },
  { id: "q5", type: "approval", title: "Approve sourcing budget for ML Engineer", subtitle: "Estimated ₹12,000 across LinkedIn + Naukri", href: "/dashboard/jobs/JOB-1040", urgent: false },
];

// AI insights cards
export interface AiInsight {
  id: string;
  tone: "warning" | "info" | "success";
  title: string;
  body: string;
  cta?: { label: string; href: string };
}

export const aiInsights: AiInsight[] = [
  {
    id: "ins1",
    tone: "warning",
    title: "Sourcing for Senior Backend Engineer is slow",
    body: "Only 47 candidates after 23 days vs the usual 80+. Loosening the location filter to include Pune & Hyderabad could surface 32+ more profiles.",
    cta: { label: "Review filters", href: "/dashboard/jobs/JOB-1042" },
  },
  {
    id: "ins2",
    tone: "warning",
    title: "Vikram's Tech-2 pass-rate dropped to 42%",
    body: "Down from 61% last month. The new system-design questions may be calibrated too hard. Recommend reviewing the question bank.",
    cta: { label: "Open agent logs", href: "/dashboard/agents" },
  },
  {
    id: "ins3",
    tone: "success",
    title: "Average days-to-hire down 23% this month",
    body: "Faster Tech-1 → Tech-2 turnaround thanks to Scheduler agent's smart-batching. 18 days now vs 23 in March.",
    cta: { label: "View analytics", href: "/dashboard/insights" },
  },
];

// Sourcing estimates — used by the New Job wizard sourcing-preview panel
export const sourcingEstimates = {
  LinkedIn: 200,
  Naukri: 450,
  GitHub: 80,
  Email: 30,
};

// Hiring funnel analytics — used by /dashboard/insights
export const conversionFunnel = [
  { stage: "Sourced", value: 200, pct: 100 },
  { stage: "Screened", value: 92, pct: 46 },
  { stage: "MCQ", value: 64, pct: 32 },
  { stage: "Coding", value: 38, pct: 19 },
  { stage: "Tech-1", value: 21, pct: 10.5 },
  { stage: "Tech-2", value: 12, pct: 6 },
  { stage: "HR", value: 7, pct: 3.5 },
  { stage: "Offered", value: 5, pct: 2.5 },
  { stage: "Hired", value: 4, pct: 2 },
];

export const timeInStage = [
  { stage: "Sourced", days: 1.2 },
  { stage: "MCQ", days: 1.8 },
  { stage: "Coding", days: 2.4 },
  { stage: "Tech-1", days: 3.1 },
  { stage: "Tech-2", days: 4.2 },
  { stage: "HR", days: 2.6 },
  { stage: "Offered", days: 3.8 },
];

export const sourceQuality = [
  { source: "LinkedIn", sourced: 80, hired: 2, hireRate: 2.5, quality: "High" as const },
  { source: "Naukri", sourced: 75, hired: 1, hireRate: 1.3, quality: "Mid" as const },
  { source: "Referral", sourced: 18, hired: 1, hireRate: 5.5, quality: "Top" as const },
  { source: "GitHub", sourced: 17, hired: 0, hireRate: 0, quality: "Mid" as const },
  { source: "Career Site", sourced: 10, hired: 0, hireRate: 0, quality: "Low" as const },
];

export const passRatesPerRound = [
  { round: "MCQ", attempts: 64, passed: 38, rate: 59 },
  { round: "Coding", attempts: 38, passed: 21, rate: 55 },
  { round: "Tech-1", attempts: 21, passed: 12, rate: 57 },
  { round: "Tech-2", attempts: 12, passed: 7, rate: 58 },
  { round: "HR", attempts: 7, passed: 5, rate: 71 },
];

export const cheatStatsByRole = [
  { role: "Senior Backend Engineer", flagged: 4, total: 47, rate: 8.5 },
  { role: "Full-Stack Developer", flagged: 2, total: 33, rate: 6.0 },
  { role: "ML Engineer (NLP)", flagged: 3, total: 19, rate: 15.8 },
  { role: "DevOps Engineer", flagged: 1, total: 22, rate: 4.5 },
  { role: "QA Automation Lead", flagged: 0, total: 11, rate: 0 },
];

export const agentDecisionBreakdown = [
  { agent: "Resume Scorer" as AgentName, advance: 92, hold: 14, reject: 36 },
  { agent: "MCQ Generator" as AgentName, advance: 38, hold: 4, reject: 22 },
  { agent: "Coding Evaluator" as AgentName, advance: 21, hold: 3, reject: 14 },
  { agent: "Tech Interviewer" as AgentName, advance: 12, hold: 2, reject: 7 },
  { agent: "HR Interviewer" as AgentName, advance: 5, hold: 1, reject: 1 },
];
