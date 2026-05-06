"""``/api/jobs`` router.

Owns the recruiter-facing job intake / list / detail / status endpoints.
The actual orchestration lives in :class:`backend.services.job_service.JobService`;
this module is a thin HTTP -> service translator.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from backend.api.dependencies import (
    get_agent_runners,
    get_application_repo,
    get_candidate_repo,
    get_generated_test_repo,
    get_job_repo,
    get_refined_jd_repo,
)
from backend.api.models import (
    GenerateJobTestsRequest,
    GenerateJobTestsResponse,
    JobDetailResponse,
    JobFullResponse,
    JobIntakeRequest,
    JobIntakeResponse,
    JobStatusUpdateRequest,
    JobSummaryResponse,
)
from backend.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    GeneratedTestRepository,
    JobRepository,
    RefinedJDRepository,
)
from backend.db.schema import GeneratedTest, Job, JobStatus
from backend.services.job_service import JobService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _service(
    job_repo: JobRepository,
    refined_jd_repo: RefinedJDRepository,
    candidate_repo: CandidateRepository,
    application_repo: ApplicationRepository,
    runners: Any,
) -> JobService:
    """Construct a ``JobService`` from injected collaborators."""

    return JobService(
        job_repo=job_repo,
        refined_jd_repo=refined_jd_repo,
        candidate_repo=candidate_repo,
        application_repo=application_repo,
        runners=runners,
    )


def _job_to_summary(job: Job) -> JobSummaryResponse:
    """Project a ``Job`` document into the lightweight summary model."""

    return JobSummaryResponse(
        id=job.id,
        title=job.title,
        status=job.status,
        location=job.location,
        salary_min_lpa=job.salary_min_lpa,
        salary_max_lpa=job.salary_max_lpa,
        openings_count=job.openings_count,
        refined_jd_id=job.refined_jd_id,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


@router.post("/", response_model=JobIntakeResponse, status_code=201)
async def create_job(
    request: JobIntakeRequest,
    background: BackgroundTasks,
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    runners: Any = Depends(get_agent_runners),
) -> JobIntakeResponse:
    """Refine a recruiter brief, persist the JD + Job, optionally source.

    Args:
        request: Intake form payload.
        background: FastAPI background-task scheduler.
        job_repo: Injected ``JobRepository``.
        refined_jd_repo: Injected ``RefinedJDRepository``.
        candidate_repo: Injected ``CandidateRepository``.
        application_repo: Injected ``ApplicationRepository``.
        runners: Injected agent-runner namespace.

    Returns:
        ``JobIntakeResponse`` with new ids and the post-refinement status.
    """

    if request.salary_max_lpa < request.salary_min_lpa:
        raise HTTPException(status_code=422, detail="salary_max_lpa must be >= salary_min_lpa.")
    if request.experience_years_max < request.experience_years_min:
        raise HTTPException(
            status_code=422,
            detail="experience_years_max must be >= experience_years_min.",
        )

    service = _service(
        job_repo, refined_jd_repo, candidate_repo, application_repo, runners
    )
    result = await service.create_job(request.model_dump())

    if request.auto_source:
        background.add_task(
            service.run_sourcer_for_job,
            result["job_id"],
            result["refined_jd_id"],
        )
    return JobIntakeResponse(
        job_id=result["job_id"],
        refined_jd_id=result["refined_jd_id"],
        status=result["status"],
        auto_source_scheduled=request.auto_source,
    )


@router.get("/", response_model=list[JobSummaryResponse])
async def list_jobs(
    status: JobStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    runners: Any = Depends(get_agent_runners),
) -> list[JobSummaryResponse]:
    """Return a paged list of jobs.

    Args:
        status: Optional status filter.
        limit: Page cap.

    Returns:
        List of job summaries.
    """

    service = _service(
        job_repo, refined_jd_repo, candidate_repo, application_repo, runners
    )
    return [_job_to_summary(j) for j in service.list_jobs(status=status, limit=limit)]


@router.get("/{job_id}", response_model=JobDetailResponse)
async def get_job(
    job_id: str,
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    runners: Any = Depends(get_agent_runners),
) -> JobDetailResponse:
    """Return a single job + linked RefinedJD + candidate count."""

    service = _service(
        job_repo, refined_jd_repo, candidate_repo, application_repo, runners
    )
    detail = service.get_job_detail(job_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
    return JobDetailResponse(
        job=_job_to_summary(detail["job"]),
        refined_jd=(
            detail["refined_jd"].model_dump(mode="json")
            if detail["refined_jd"] is not None
            else None
        ),
        candidate_count=detail["candidate_count"],
    )


@router.get("/{job_id}/full", response_model=JobFullResponse)
async def get_job_full(
    job_id: str,
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    generated_test_repo: GeneratedTestRepository = Depends(get_generated_test_repo),
    runners: Any = Depends(get_agent_runners),
) -> JobFullResponse:
    """Return everything the recruiter dashboard needs about a job in one call.

    Combines the job summary, refined JD, candidate funnel counts and
    test-generation status into a single payload so the frontend can
    render the job page without a fan-out.
    """

    service = _service(
        job_repo, refined_jd_repo, candidate_repo, application_repo, runners
    )
    detail = service.get_job_detail(job_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")

    funnel: dict[str, int] = {}
    for application in application_repo.list_for_job(job_id, limit=500):
        funnel[application.status] = funnel.get(application.status, 0) + 1

    mcq_cached = generated_test_repo.find_by_job_and_type(job_id, "mcq")
    coding_cached = generated_test_repo.find_by_job_and_type(job_id, "coding")
    tests_generated = mcq_cached is not None and coding_cached is not None
    generated_at = None
    if mcq_cached and coding_cached:
        # Pick the older of the two so "generated_at" reflects the moment
        # the *full* test suite became available for this job.
        generated_at = min(mcq_cached.generated_at, coding_cached.generated_at)
    elif mcq_cached:
        generated_at = mcq_cached.generated_at
    elif coding_cached:
        generated_at = coding_cached.generated_at

    return JobFullResponse(
        job=_job_to_summary(detail["job"]),
        refined_jd=(
            detail["refined_jd"].model_dump(mode="json")
            if detail["refined_jd"] is not None
            else None
        ),
        candidate_count=detail["candidate_count"],
        tests_generated=tests_generated,
        mcq_test_id=mcq_cached.test_id if mcq_cached else None,
        coding_test_id=coding_cached.test_id if coding_cached else None,
        tests_generated_at=generated_at,
        funnel=funnel,
    )


@router.post(
    "/{job_id}/generate-tests",
    response_model=GenerateJobTestsResponse,
    status_code=201,
)
async def generate_job_tests(
    job_id: str,
    request: GenerateJobTestsRequest,
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    generated_test_repo: GeneratedTestRepository = Depends(get_generated_test_repo),
    runners: Any = Depends(get_agent_runners),
) -> GenerateJobTestsResponse:
    """Generate (or fetch cached) per-role MCQ + coding tests.

    Triggered when the recruiter clicks "Source candidates" or otherwise
    finalises a job. Calls the real Gemini-backed agents to produce the
    tests, persists them to the ``generated_tests`` collection, and
    returns the ids the frontend can hand to candidates.

    Falls back to deterministic stub fixtures when the LLM credentials
    are missing or the agent invocation fails, so the demo flow never
    blocks on network / quota.
    """

    job = job_repo.get_by_id(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
    refined = refined_jd_repo.get_by_id(job.refined_jd_id)
    if refined is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Refined JD {job.refined_jd_id} for job {job_id} not "
                "found — cannot generate tests."
            ),
        )

    refined_dict = refined.model_dump(mode="json")

    # Idempotency: reuse cached tests unless the caller forces regeneration.
    cached_mcq = generated_test_repo.find_by_job_and_type(job_id, "mcq")
    cached_coding = generated_test_repo.find_by_job_and_type(job_id, "coding")
    if (
        not request.force_regenerate
        and cached_mcq is not None
        and cached_coding is not None
    ):
        return GenerateJobTestsResponse(
            job_id=job_id,
            mcq_test_id=cached_mcq.test_id,
            coding_test_id=cached_coding.test_id,
            generated_at=min(cached_mcq.generated_at, cached_coding.generated_at),
            status="cached",
            used_stub=cached_mcq.used_stub or cached_coding.used_stub,
        )

    used_stub = not _runners_will_use_llm(runners)

    mcq_payload = await runners.generate_mcq_test(
        refined_dict,
        job_id=job_id,
        num_questions=request.num_mcq_questions,
        time_limit_minutes=request.mcq_time_limit_minutes,
    )
    coding_payload = await runners.generate_coding_test(
        refined_dict,
        job_id=job_id,
        num_problems=request.num_coding_problems,
    )

    # Stub payloads tag themselves via ``generation_seed.stub`` — surface
    # that to the caller so the frontend can show a "demo data" banner.
    mcq_seed = mcq_payload.get("generation_seed") or {}
    coding_seed = coding_payload.get("generation_seed") or {}
    payload_used_stub = bool(
        mcq_seed.get("stub") or coding_seed.get("stub") or used_stub
    )

    mcq_doc_id = generated_test_repo.create(
        GeneratedTest(
            job_id=job_id,
            type="mcq",
            test_id=mcq_payload["id"],
            payload=mcq_payload,
            used_stub=payload_used_stub,
        )
    )
    coding_doc_id = generated_test_repo.create(
        GeneratedTest(
            job_id=job_id,
            type="coding",
            test_id=coding_payload["id"],
            payload=coding_payload,
            used_stub=payload_used_stub,
        )
    )
    logger.info(
        "Generated tests for job=%s mcq_doc=%s coding_doc=%s stub=%s",
        job_id,
        mcq_doc_id,
        coding_doc_id,
        payload_used_stub,
    )

    status: str
    if payload_used_stub:
        status = "stub_mode"
    elif request.force_regenerate and (cached_mcq or cached_coding):
        status = "regenerated"
    else:
        status = "success"

    return GenerateJobTestsResponse(
        job_id=job_id,
        mcq_test_id=mcq_payload["id"],
        coding_test_id=coding_payload["id"],
        generated_at=datetime.now(tz=timezone.utc),
        status=status,  # type: ignore[arg-type]
        used_stub=payload_used_stub,
    )


def _runners_will_use_llm(runners: Any) -> bool:
    """Return ``True`` when ``runners`` is the live agent_runners module.

    Tests inject a stub object for ``runners`` — that path always counts
    as "stub mode" regardless of the environment, which keeps test
    assertions deterministic.
    """

    module_name = getattr(runners, "__name__", "")
    if module_name != "backend.api.agent_runners":
        return False
    llm_available = getattr(runners, "_llm_available", None)
    if not callable(llm_available):
        return False
    try:
        return bool(llm_available())
    except Exception:  # pragma: no cover - defensive
        return False


@router.put("/{job_id}/status", response_model=JobSummaryResponse)
async def update_job_status(
    job_id: str,
    request: JobStatusUpdateRequest,
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    runners: Any = Depends(get_agent_runners),
) -> JobSummaryResponse:
    """Patch ``Job.status``."""

    service = _service(
        job_repo, refined_jd_repo, candidate_repo, application_repo, runners
    )
    job = service.update_status(job_id, request.status)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
    return _job_to_summary(job)


__all__: list[str] = ["router"]
