"""``/api/applications`` router.

Owns the candidate <-> job linkage: create an Application, list / get
existing ones, and advance an application to the next round.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.dependencies import (
    get_application_repo,
    get_candidate_repo,
    get_job_repo,
    get_round_repo,
)
from backend.api.models import (
    ApplicationAdvanceResponse,
    ApplicationCreateRequest,
    ApplicationDetailResponse,
    ApplicationSummaryResponse,
)
from backend.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    JobRepository,
    RoundRepository,
)
from backend.db.schema import Application, ApplicationStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/applications", tags=["applications"])


# Round-progression order. Index = ``current_round`` after that round
# completes, value = the resulting ``ApplicationStatus`` literal.
_ROUND_ORDER: list[ApplicationStatus] = [
    "mcq_pending",
    "coding_pending",
    "tech1_scheduled",
    "tech2_scheduled",
    "hr_scheduled",
    "offered",
]


def _summary(application: Application) -> ApplicationSummaryResponse:
    """Project an ``Application`` into the wire-friendly summary."""

    return ApplicationSummaryResponse(
        id=application.id,
        job_id=application.job_id,
        candidate_id=application.candidate_id,
        status=application.status,
        current_round=application.current_round,
        resume_score=application.resume_score,
        created_at=application.created_at,
    )


@router.post("/", response_model=ApplicationSummaryResponse, status_code=201)
async def create_application(
    request: ApplicationCreateRequest,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    job_repo: JobRepository = Depends(get_job_repo),
) -> ApplicationSummaryResponse:
    """Link a candidate to a job by creating an ``Application`` document."""

    if candidate_repo.get_by_id(request.candidate_id) is None:
        raise HTTPException(
            status_code=404,
            detail=f"Candidate {request.candidate_id} not found.",
        )
    if job_repo.get_by_id(request.job_id) is None:
        raise HTTPException(status_code=404, detail=f"Job {request.job_id} not found.")

    application = Application(
        job_id=request.job_id,
        candidate_id=request.candidate_id,
        status="new",
    )
    new_id = application_repo.create(application)
    persisted = application_repo.get_by_id(new_id)
    assert persisted is not None  # noqa: S101 - just-created
    return _summary(persisted)


@router.get("/", response_model=list[ApplicationSummaryResponse])
async def list_applications(
    job_id: str | None = Query(default=None),
    candidate_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    application_repo: ApplicationRepository = Depends(get_application_repo),
) -> list[ApplicationSummaryResponse]:
    """Return applications filtered by job and/or candidate."""

    filt: dict[str, Any] = {}
    if job_id:
        filt["job_id"] = job_id
    if candidate_id:
        filt["candidate_id"] = candidate_id
    apps = application_repo.list(filter=filt or None, limit=limit)
    return [_summary(a) for a in apps]


@router.get("/{application_id}", response_model=ApplicationDetailResponse)
async def get_application(
    application_id: str,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
) -> ApplicationDetailResponse:
    """Return a single application + every round attached to it."""

    application = application_repo.get_by_id(application_id)
    if application is None:
        raise HTTPException(
            status_code=404, detail=f"Application {application_id} not found."
        )
    rounds = round_repo.list_for_application(application_id)
    return ApplicationDetailResponse(
        application=_summary(application),
        rounds=[r.model_dump(mode="json") for r in rounds],
    )


@router.put(
    "/{application_id}/advance", response_model=ApplicationAdvanceResponse
)
async def advance_application(
    application_id: str,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
) -> ApplicationAdvanceResponse:
    """Advance an application to the next round."""

    application = application_repo.get_by_id(application_id)
    if application is None:
        raise HTTPException(
            status_code=404, detail=f"Application {application_id} not found."
        )

    rounds = round_repo.list_for_application(application_id)
    if rounds and any(r.status not in {"completed", "cancelled"} for r in rounds[-1:]):
        # Only the most recent round needs to be terminal before advancing.
        last = rounds[-1]
        if last.status not in {"completed", "cancelled"}:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Cannot advance: round {last.id} is still {last.status!r}."
                ),
            )

    # ``Round`` schema caps round_number at 5 so we mirror that here even
    # though the funnel has six terminal labels (5 rounds + offered).
    next_round = min(application.current_round + 1, 5)
    new_status = _ROUND_ORDER[min(application.current_round, len(_ROUND_ORDER) - 1)]
    application_repo.update(
        application_id,
        {"current_round": next_round, "status": new_status},
    )
    return ApplicationAdvanceResponse(
        application_id=application_id,
        new_status=new_status,
        new_round=next_round,
    )


__all__: list[str] = ["router"]
