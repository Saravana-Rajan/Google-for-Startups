"""``/api/jobs`` router.

Owns the recruiter-facing job intake / list / detail / status endpoints.
The actual orchestration lives in :class:`backend.services.job_service.JobService`;
this module is a thin HTTP -> service translator.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from backend.api.dependencies import (
    get_agent_runners,
    get_application_repo,
    get_candidate_repo,
    get_job_repo,
    get_refined_jd_repo,
)
from backend.api.models import (
    JobDetailResponse,
    JobIntakeRequest,
    JobIntakeResponse,
    JobStatusUpdateRequest,
    JobSummaryResponse,
)
from backend.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    JobRepository,
    RefinedJDRepository,
)
from backend.db.schema import Job, JobStatus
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
