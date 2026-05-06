"""``/api/applications`` router.

Owns the candidate <-> job linkage: create an Application, list / get
existing ones, and advance an application to the next round.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.dependencies import (
    get_agent_runners,
    get_application_repo,
    get_candidate_repo,
    get_generated_test_repo,
    get_job_repo,
    get_refined_jd_repo,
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
    GeneratedTestRepository,
    JobRepository,
    RefinedJDRepository,
    RoundRepository,
)
from backend.db.schema import (
    Application,
    ApplicationStatus,
    GeneratedTest,
    Round,
    RoundType,
)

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


# Round-number -> ``RoundType`` literal for the test-bearing rounds. Used
# by ``POST /api/applications/{id}/advance`` to decide whether a freshly
# advanced application also needs a Round + cached test attached.
_ROUND_TYPE_BY_NUMBER: dict[int, RoundType] = {
    1: "mcq",
    2: "coding",
}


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


async def _advance_core(
    application_id: str,
    *,
    auto_generate_tests: bool,
    application_repo: ApplicationRepository,
    round_repo: RoundRepository,
    job_repo: JobRepository,
    refined_jd_repo: RefinedJDRepository,
    generated_test_repo: GeneratedTestRepository,
    runners: Any,
) -> ApplicationAdvanceResponse:
    """Shared body for both the PUT and POST advance entry points.

    Args:
        application_id: Application to advance.
        auto_generate_tests: If ``True`` (POST path), generate or
            attach a test for the new round when applicable. The PUT
            path keeps the original write-only behaviour.
        application_repo: Application repo.
        round_repo: Round repo.
        job_repo: Job repo (only consulted when ``auto_generate_tests``).
        refined_jd_repo: RefinedJD repo (only consulted when
            ``auto_generate_tests``).
        generated_test_repo: GeneratedTest repo (only consulted when
            ``auto_generate_tests``).
        runners: Agent-runner namespace (only consulted when
            ``auto_generate_tests``).

    Returns:
        The advance response with previous_round + new_round +
        optional test_id_if_generated.
    """

    application = application_repo.get_by_id(application_id)
    if application is None:
        raise HTTPException(
            status_code=404, detail=f"Application {application_id} not found."
        )

    rounds = round_repo.list_for_application(application_id)
    if rounds:
        last = rounds[-1]
        if last.status not in {"completed", "cancelled"}:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Cannot advance: round {last.id} is still {last.status!r}."
                ),
            )

    previous_round = application.current_round
    # ``Round`` schema caps round_number at 5 so we mirror that here even
    # though the funnel has six terminal labels (5 rounds + offered).
    next_round = min(previous_round + 1, 5)
    new_status = _ROUND_ORDER[min(previous_round, len(_ROUND_ORDER) - 1)]
    application_repo.update(
        application_id,
        {"current_round": next_round, "status": new_status},
    )

    test_id_if_generated: str | None = None
    if auto_generate_tests:
        test_id_if_generated = await _attach_test_for_round(
            application=application,
            new_round_number=next_round,
            round_repo=round_repo,
            job_repo=job_repo,
            refined_jd_repo=refined_jd_repo,
            generated_test_repo=generated_test_repo,
            runners=runners,
        )

    return ApplicationAdvanceResponse(
        application_id=application_id,
        new_status=new_status,
        new_round=next_round,
        previous_round=previous_round,
        test_id_if_generated=test_id_if_generated,
    )


async def _attach_test_for_round(
    *,
    application: Application,
    new_round_number: int,
    round_repo: RoundRepository,
    job_repo: JobRepository,
    refined_jd_repo: RefinedJDRepository,
    generated_test_repo: GeneratedTestRepository,
    runners: Any,
) -> str | None:
    """Generate (or fetch cached) test + Round for the new stage.

    Returns the underlying ``test_id`` when a test was attached, ``None``
    for interview rounds (which use the scheduling endpoint instead) or
    when the parent job / refined JD is missing.
    """

    round_type = _ROUND_TYPE_BY_NUMBER.get(new_round_number)
    if round_type is None:
        return None

    job = job_repo.get_by_id(application.job_id)
    if job is None:
        return None
    refined = refined_jd_repo.get_by_id(job.refined_jd_id)
    if refined is None:
        return None
    refined_dict = refined.model_dump(mode="json")

    cached = generated_test_repo.find_by_job_and_type(application.job_id, round_type)
    if cached is None:
        if round_type == "mcq":
            payload = await runners.generate_mcq_test(
                refined_dict, job_id=application.job_id
            )
        else:
            payload = await runners.generate_coding_test(
                refined_dict, job_id=application.job_id
            )
        seed = payload.get("generation_seed") or {}
        used_stub = bool(seed.get("stub"))
        generated_test_repo.create(
            GeneratedTest(
                job_id=application.job_id,
                type=round_type,
                test_id=payload["id"],
                payload=payload,
                used_stub=used_stub,
            )
        )
        test_payload = payload
    else:
        test_payload = cached.payload

    max_score = (
        float(test_payload.get("total_marks", len(test_payload.get("questions", []))))
        if round_type == "mcq"
        else 100.0
    )
    round_repo.create(
        Round(
            application_id=application.id,
            round_number=new_round_number,
            type=round_type,
            status="scheduled",
            max_score=max_score,
            raw_responses={"test": test_payload},
        )
    )
    return str(test_payload.get("id"))


@router.put(
    "/{application_id}/advance", response_model=ApplicationAdvanceResponse
)
async def advance_application(
    application_id: str,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    generated_test_repo: GeneratedTestRepository = Depends(get_generated_test_repo),
    runners: Any = Depends(get_agent_runners),
) -> ApplicationAdvanceResponse:
    """Advance an application to the next round (write-only, no test gen)."""

    return await _advance_core(
        application_id,
        auto_generate_tests=False,
        application_repo=application_repo,
        round_repo=round_repo,
        job_repo=job_repo,
        refined_jd_repo=refined_jd_repo,
        generated_test_repo=generated_test_repo,
        runners=runners,
    )


@router.post(
    "/{application_id}/advance",
    response_model=ApplicationAdvanceResponse,
    status_code=200,
)
async def advance_application_with_test(
    application_id: str,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    generated_test_repo: GeneratedTestRepository = Depends(get_generated_test_repo),
    runners: Any = Depends(get_agent_runners),
) -> ApplicationAdvanceResponse:
    """Advance the application AND auto-generate the next round's test.

    Mirrors the PUT endpoint but additionally:
        * Creates a ``Round`` document for the new stage.
        * Pulls the cached MCQ / coding test for the parent job (or
          generates one on the fly if the cache is empty).
        * Returns the underlying ``test_id`` so the frontend can deep-link
          straight into the candidate's test page.
    """

    return await _advance_core(
        application_id,
        auto_generate_tests=True,
        application_repo=application_repo,
        round_repo=round_repo,
        job_repo=job_repo,
        refined_jd_repo=refined_jd_repo,
        generated_test_repo=generated_test_repo,
        runners=runners,
    )


__all__: list[str] = ["router"]
