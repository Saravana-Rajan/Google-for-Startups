"""``/api/candidates`` router.

Owns candidate listing, detail fetches, resume uploads (multipart ->
GCS) and the resume-scoring trigger. Orchestration lives in
:class:`backend.services.candidate_service.CandidateService`.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
)

from backend.api.dependencies import (
    get_agent_runners,
    get_application_repo,
    get_candidate_repo,
    get_job_repo,
    get_refined_jd_repo,
    get_storage_bucket,
)
from backend.api.models import (
    CandidateDetailResponse,
    CandidateSummaryResponse,
    ResumeUploadResponse,
    ScoreResumeResponse,
)
from backend.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    JobRepository,
    RefinedJDRepository,
)
from backend.db.schema import Candidate, CandidateStatus
from backend.services.candidate_service import CandidateService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/candidates", tags=["candidates"])


def _service(
    candidate_repo: CandidateRepository,
    application_repo: ApplicationRepository,
    job_repo: JobRepository,
    refined_jd_repo: RefinedJDRepository,
    runners: Any,
    storage_bucket: Any,
) -> CandidateService:
    """Construct a ``CandidateService`` from injected collaborators."""

    return CandidateService(
        candidate_repo=candidate_repo,
        application_repo=application_repo,
        job_repo=job_repo,
        refined_jd_repo=refined_jd_repo,
        runners=runners,
        storage_bucket=storage_bucket,
    )


def _candidate_to_summary(candidate: Candidate) -> CandidateSummaryResponse:
    """Project a ``Candidate`` document into a list-view summary."""

    return CandidateSummaryResponse(
        id=candidate.id,
        name=candidate.name,
        email=candidate.email,
        source=str(candidate.source),
        status=candidate.status,
        skills=candidate.skills,
        experience_years=candidate.experience_years,
        resume_url=str(candidate.resume_url) if candidate.resume_url else None,
        created_at=candidate.created_at,
    )


@router.get("/", response_model=list[CandidateSummaryResponse])
async def list_candidates(
    job_id: str | None = Query(default=None),
    status: CandidateStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    runners: Any = Depends(get_agent_runners),
    bucket: Any = Depends(get_storage_bucket),
) -> list[CandidateSummaryResponse]:
    """Return candidates filtered by job and/or status."""

    service = _service(
        candidate_repo, application_repo, job_repo, refined_jd_repo, runners, bucket
    )
    candidates = service.list_candidates(job_id=job_id, status=status, limit=limit)
    return [_candidate_to_summary(c) for c in candidates]


@router.get("/{candidate_id}", response_model=CandidateDetailResponse)
async def get_candidate(
    candidate_id: str,
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    runners: Any = Depends(get_agent_runners),
    bucket: Any = Depends(get_storage_bucket),
) -> CandidateDetailResponse:
    """Return a candidate + most recent score + applications."""

    service = _service(
        candidate_repo, application_repo, job_repo, refined_jd_repo, runners, bucket
    )
    detail = service.get_candidate_detail(candidate_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found.")
    return CandidateDetailResponse(
        candidate=_candidate_to_summary(detail["candidate"]),
        resume_score=detail["resume_score"],
        applications=[a.model_dump(mode="json") for a in detail["applications"]],
    )


@router.post(
    "/{candidate_id}/score-resume", response_model=ScoreResumeResponse, status_code=200
)
async def score_resume(
    candidate_id: str,
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    runners: Any = Depends(get_agent_runners),
    bucket: Any = Depends(get_storage_bucket),
) -> ScoreResumeResponse:
    """Run the Resume Scorer over the candidate's stored resume PDF."""

    service = _service(
        candidate_repo, application_repo, job_repo, refined_jd_repo, runners, bucket
    )
    result = await service.score_resume_for_candidate(candidate_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Candidate {candidate_id} has no scoring context — "
                "ensure the candidate has at least one application linked to a job."
            ),
        )
    return ScoreResumeResponse(**result)


@router.post("/upload-resume", response_model=ResumeUploadResponse, status_code=201)
async def upload_resume(
    file: UploadFile = File(..., description="Resume PDF (multipart/form-data)."),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    runners: Any = Depends(get_agent_runners),
    bucket: Any = Depends(get_storage_bucket),
) -> ResumeUploadResponse:
    """Accept a multipart PDF, store it in GCS, and return its gs:// URI."""

    if file.content_type and not file.content_type.startswith("application/pdf"):
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported content type {file.content_type!r}; expected application/pdf.",
        )
    payload = await file.read()
    if not payload:
        raise HTTPException(status_code=422, detail="Uploaded file is empty.")
    service = _service(
        candidate_repo, application_repo, job_repo, refined_jd_repo, runners, bucket
    )
    result = service.store_resume(
        payload, file.filename or "resume.pdf", file.content_type or "application/pdf"
    )
    return ResumeUploadResponse(**result)


__all__: list[str] = ["router"]
