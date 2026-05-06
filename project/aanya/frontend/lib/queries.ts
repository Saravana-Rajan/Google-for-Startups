/**
 * TanStack Query hooks for every Aanya backend endpoint.
 *
 * Conventions:
 *  - Query keys are tuples: `["jobs"]`, `["job", id]`, `["candidates", { jobId }]`.
 *  - Mutations invalidate the relevant lists on success.
 *  - Every hook is strictly typed — no `any`.
 *  - When the backend is unreachable, queries throw an `ApiError` with status 0;
 *    consumers can detect this via `error instanceof ApiError && error.status === 0`
 *    and render a "API unreachable" banner with mock-data fallback.
 */

"use client";

import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";
import {
  apiDelete,
  apiGet,
  apiPost,
  apiPut,
  ApiError,
} from "./api-client";
import type {
  Application,
  Asset,
  AssetAssignmentRequest,
  AssetSummary,
  Candidate,
  CodingResult,
  CodingSubmission,
  CodingTest,
  DashboardSummary,
  Job,
  JobIntakeRequest,
  MCQResponse,
  MCQResult,
  MCQTest,
  RoundTest,
} from "./types";

// ---------------------------------------------------------------------------
// Jobs
// ---------------------------------------------------------------------------

export const jobKeys = {
  all: ["jobs"] as const,
  list: () => [...jobKeys.all, "list"] as const,
  detail: (id: string) => [...jobKeys.all, "detail", id] as const,
};

export function useJobs(): UseQueryResult<Job[], ApiError> {
  return useQuery({
    queryKey: jobKeys.list(),
    queryFn: () => apiGet<Job[]>("/api/jobs"),
  });
}

export function useJob(id: string | undefined): UseQueryResult<Job, ApiError> {
  return useQuery({
    queryKey: jobKeys.detail(id ?? ""),
    queryFn: () => apiGet<Job>(`/api/jobs/${id}`),
    enabled: Boolean(id),
  });
}

export function useCreateJob(): UseMutationResult<
  Job,
  ApiError,
  JobIntakeRequest
> {
  const qc = useQueryClient();
  return useMutation<Job, ApiError, JobIntakeRequest>({
    mutationFn: (body) => apiPost<Job>("/api/jobs", body),
    onSuccess: (job) => {
      qc.invalidateQueries({ queryKey: jobKeys.list() });
      qc.setQueryData(jobKeys.detail(job.id), job);
    },
  });
}

export function useUpdateJob(): UseMutationResult<
  Job,
  ApiError,
  { id: string; patch: Partial<JobIntakeRequest> }
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, patch }) => apiPut<Job>(`/api/jobs/${id}`, patch),
    onSuccess: (job) => {
      qc.invalidateQueries({ queryKey: jobKeys.list() });
      qc.setQueryData(jobKeys.detail(job.id), job);
    },
  });
}

// ---------------------------------------------------------------------------
// Candidates
// ---------------------------------------------------------------------------

export const candidateKeys = {
  all: ["candidates"] as const,
  list: (jobId?: string) =>
    [...candidateKeys.all, "list", { jobId: jobId ?? null }] as const,
  detail: (id: string) => [...candidateKeys.all, "detail", id] as const,
};

export function useCandidates(
  jobId?: string
): UseQueryResult<Candidate[], ApiError> {
  return useQuery({
    queryKey: candidateKeys.list(jobId),
    queryFn: () => {
      const path = jobId
        ? `/api/candidates?job_id=${encodeURIComponent(jobId)}`
        : "/api/candidates";
      return apiGet<Candidate[]>(path);
    },
  });
}

export function useCandidate(
  id: string | undefined
): UseQueryResult<Candidate, ApiError> {
  return useQuery({
    queryKey: candidateKeys.detail(id ?? ""),
    queryFn: () => apiGet<Candidate>(`/api/candidates/${id}`),
    enabled: Boolean(id),
  });
}

// ---------------------------------------------------------------------------
// Applications
// ---------------------------------------------------------------------------

export const applicationKeys = {
  all: ["applications"] as const,
  detail: (id: string) => [...applicationKeys.all, "detail", id] as const,
  rounds: (id: string) => [...applicationKeys.all, "rounds", id] as const,
};

export function useApplication(
  id: string | undefined
): UseQueryResult<Application, ApiError> {
  return useQuery({
    queryKey: applicationKeys.detail(id ?? ""),
    queryFn: () => apiGet<Application>(`/api/applications/${id}`),
    enabled: Boolean(id),
  });
}

export function useCreateApplication(): UseMutationResult<
  Application,
  ApiError,
  { job_id: string; candidate_id: string }
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => apiPost<Application>("/api/applications", body),
    onSuccess: (app) => {
      qc.invalidateQueries({ queryKey: candidateKeys.all });
      qc.invalidateQueries({ queryKey: jobKeys.detail(app.job_id) });
    },
  });
}

// ---------------------------------------------------------------------------
// Rounds — MCQ
// ---------------------------------------------------------------------------

export function useGenerateMCQ(): UseMutationResult<
  MCQTest,
  ApiError,
  { application_id: string }
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ application_id }) =>
      apiPost<MCQTest>(`/api/rounds/${application_id}/generate-mcq`),
    onSuccess: (test) => {
      qc.setQueryData(["round", test.round_id, "test"], test);
    },
  });
}

export function useSubmitMCQ(): UseMutationResult<
  MCQResult,
  ApiError,
  { round_id: string; responses: MCQResponse[] }
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ round_id, responses }) =>
      apiPost<MCQResult>(`/api/rounds/${round_id}/submit-mcq`, { responses }),
    onSuccess: (_res, vars) => {
      qc.invalidateQueries({ queryKey: ["round", vars.round_id] });
      qc.invalidateQueries({ queryKey: applicationKeys.all });
    },
  });
}

// ---------------------------------------------------------------------------
// Rounds — Coding
// ---------------------------------------------------------------------------

export function useGenerateCoding(): UseMutationResult<
  CodingTest,
  ApiError,
  { application_id: string }
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ application_id }) =>
      apiPost<CodingTest>(`/api/rounds/${application_id}/generate-coding`),
    onSuccess: (test) => {
      qc.setQueryData(["round", test.round_id, "test"], test);
    },
  });
}

export function useSubmitCoding(): UseMutationResult<
  CodingResult,
  ApiError,
  { round_id: string; submission: CodingSubmission }
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ round_id, submission }) =>
      apiPost<CodingResult>(
        `/api/rounds/${round_id}/submit-coding`,
        submission
      ),
    onSuccess: (_res, vars) => {
      qc.invalidateQueries({ queryKey: ["round", vars.round_id] });
      qc.invalidateQueries({ queryKey: applicationKeys.all });
    },
  });
}

/**
 * Generic "fetch the test for this round" hook used by the candidate portal.
 * The backend returns either an MCQTest or a CodingTest depending on round.type.
 */
export function useFetchTest(
  roundId: string | undefined
): UseQueryResult<RoundTest, ApiError> {
  return useQuery({
    queryKey: ["round", roundId ?? "", "test"],
    queryFn: () => apiGet<RoundTest>(`/api/rounds/${roundId}/test`),
    enabled: Boolean(roundId),
  });
}

// ---------------------------------------------------------------------------
// Assets
// ---------------------------------------------------------------------------

export const assetKeys = {
  all: ["assets"] as const,
  list: () => [...assetKeys.all, "list"] as const,
  summary: () => [...assetKeys.all, "summary"] as const,
};

export function useAssets(): UseQueryResult<Asset[], ApiError> {
  return useQuery({
    queryKey: assetKeys.list(),
    queryFn: () => apiGet<Asset[]>("/api/assets"),
  });
}

export function useAssetSummary(): UseQueryResult<AssetSummary[], ApiError> {
  return useQuery({
    queryKey: assetKeys.summary(),
    queryFn: () => apiGet<AssetSummary[]>("/api/assets/summary"),
  });
}

export function useAssignAssets(): UseMutationResult<
  Asset,
  ApiError,
  AssetAssignmentRequest
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => apiPost<Asset>("/api/assets/assign", body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: assetKeys.all });
    },
  });
}

// ---------------------------------------------------------------------------
// Dashboard summary
// ---------------------------------------------------------------------------

export function useDashboardSummary(): UseQueryResult<
  DashboardSummary,
  ApiError
> {
  return useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: () => apiGet<DashboardSummary>("/api/dashboard/summary"),
  });
}

// ---------------------------------------------------------------------------
// Misc helpers
// ---------------------------------------------------------------------------

/**
 * Type guard so callers can pattern-match on the discriminator without `any`.
 */
export function isMcqTest(test: RoundTest): test is MCQTest {
  return Array.isArray((test as MCQTest).questions);
}

export function isCodingTest(test: RoundTest): test is CodingTest {
  return Boolean((test as CodingTest).problem);
}

export function useDeleteJob(): UseMutationResult<void, ApiError, string> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => apiDelete<void>(`/api/jobs/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: jobKeys.all });
    },
  });
}
