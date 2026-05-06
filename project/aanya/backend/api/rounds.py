"""``/api/rounds`` router.

Owns every per-round endpoint:

* MCQ generate / fetch / submit
* Coding generate / submit
* Cheat-event ingest + per-frame webcam analysis
* Interview scheduling

Each handler delegates to the agent-runner adapters in
``backend.api.agent_runners`` so the wire contract is identical whether
the underlying agent is fully implemented, partially implemented, or
not yet importable.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from backend.api.dependencies import (
    get_agent_runners,
    get_application_repo,
    get_candidate_repo,
    get_cheat_flag_repo,
    get_generated_test_repo,
    get_job_repo,
    get_refined_jd_repo,
    get_round_repo,
)
from backend.api.models import (
    CheatEventsBatch,
    CheatFrameRequest,
    CodingRoundSubmission,
    GenerateCodingRequest,
    GenerateCodingResponse,
    GenerateMCQRequest,
    GenerateMCQResponse,
    MCQAnswerSubmission,
    SchedulingRequest,
    SchedulingResponse,
    TestForCandidateResponse,
)
from backend.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    CheatFlagRepository,
    GeneratedTestRepository,
    JobRepository,
    RefinedJDRepository,
    RoundRepository,
)
from backend.db.schema import CheatFlag, Round, RoundType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/rounds", tags=["rounds"])


# Map round type -> 1-indexed sequence number used by ``Round.round_number``.
_ROUND_NUMBER: dict[RoundType, int] = {
    "mcq": 1,
    "coding": 2,
    "tech1": 3,
    "tech2": 4,
    "hr": 5,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _refined_jd_for_application(
    application_id: str,
    application_repo: ApplicationRepository,
    job_repo: JobRepository,
    refined_jd_repo: RefinedJDRepository,
) -> tuple[Any, dict[str, Any]] | None:
    """Resolve the (application, refined_jd_dict) pair for a round operation.

    Args:
        application_id: Firestore id of the parent application.
        application_repo: Application repo dependency.
        job_repo: Job repo dependency.
        refined_jd_repo: RefinedJD repo dependency.

    Returns:
        ``(application, refined_jd_dict)`` tuple, or ``None`` if any
        link in the chain is missing.
    """

    application = application_repo.get_by_id(application_id)
    if application is None:
        return None
    job = job_repo.get_by_id(application.job_id)
    if job is None:
        return None
    refined = refined_jd_repo.get_by_id(job.refined_jd_id)
    if refined is None:
        return None
    return application, refined.model_dump(mode="json")


def _strip_test_for_candidate(
    test: dict[str, Any], round_type: RoundType
) -> dict[str, Any]:
    """Drop answer keys / explanations from a test before sending to the candidate.

    Args:
        test: Stored test payload.
        round_type: ``mcq`` or ``coding``.

    Returns:
        Sanitised dict safe to stream into the browser.
    """

    sanitised = dict(test)
    if round_type == "mcq":
        sanitised["questions"] = [
            {k: v for k, v in q.items() if k not in {"correct_answer_index", "explanation"}}
            for q in sanitised.get("questions", [])
        ]
    elif round_type == "coding":
        sanitised["problems"] = [
            {
                **p,
                "test_cases": [
                    {k: v for k, v in tc.items() if k != "expected_output"}
                    for tc in p.get("test_cases", [])
                    if not tc.get("is_hidden", False)
                ],
            }
            for p in sanitised.get("problems", [])
        ]
    return sanitised


# ---------------------------------------------------------------------------
# MCQ
# ---------------------------------------------------------------------------


@router.post(
    "/{application_id}/generate-mcq",
    response_model=GenerateMCQResponse,
    status_code=201,
)
async def generate_mcq(
    application_id: str,
    request: GenerateMCQRequest,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
    runners: Any = Depends(get_agent_runners),
) -> GenerateMCQResponse:
    """Generate an MCQ test for an application and persist a Round."""

    ctx = _refined_jd_for_application(
        application_id, application_repo, job_repo, refined_jd_repo
    )
    if ctx is None:
        raise HTTPException(
            status_code=404,
            detail=f"Application {application_id} or its job/refined JD missing.",
        )
    application, refined_jd = ctx
    test = await runners.generate_mcq_test(
        refined_jd,
        job_id=application.job_id,
        num_questions=request.num_questions,
        time_limit_minutes=request.time_limit_minutes,
    )
    round_doc = Round(
        application_id=application_id,
        round_number=_ROUND_NUMBER["mcq"],
        type="mcq",
        status="scheduled",
        max_score=float(request.num_questions),
        raw_responses={"test": test},
    )
    round_id = round_repo.create(round_doc)
    return GenerateMCQResponse(
        round_id=round_id,
        test_id=test["id"],
        num_questions=request.num_questions,
        time_limit_minutes=request.time_limit_minutes,
    )


@router.get("/{round_id}/test", response_model=TestForCandidateResponse)
async def get_test_for_candidate(
    round_id: str,
    type: RoundType | None = None,
    round_repo: RoundRepository = Depends(get_round_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    generated_test_repo: GeneratedTestRepository = Depends(get_generated_test_repo),
) -> TestForCandidateResponse:
    """Return the candidate-safe view of a round's test content.

    Resolution order:
        1. If ``round_id`` looks like ``demo`` / ``demo-*`` / ``sample-*``
           we serve a deterministic stub MCQ test so the frontend's demo
           mode always has something to render — no DB hit.
        2. If a real round exists *and* has a test attached, return it.
        3. If the round exists but has no test attached, fall back to the
           job-level cached ``generated_tests`` entry.
        4. Otherwise 404.

    The ``type`` query string is optional and only used to disambiguate
    when falling back to job-level tests for a round that didn't have
    one attached (e.g. a demo round id that maps to a job).
    """

    if _is_demo_round_id(round_id):
        return _demo_test_response(round_id, type or "mcq")

    round_doc = round_repo.get_by_id(round_id)
    if round_doc is not None:
        test = round_doc.raw_responses.get("test")
        if test:
            sanitised = _strip_test_for_candidate(test, round_doc.type)
            return TestForCandidateResponse(
                round_id=round_id,
                type=round_doc.type,
                test=sanitised,
            )
        # Round exists but no inline test -- look up the job-level cache.
        application = application_repo.get_by_id(round_doc.application_id)
        if application is not None:
            cached = generated_test_repo.find_by_job_and_type(
                application.job_id, round_doc.type
            )
            if cached is not None:
                sanitised = _strip_test_for_candidate(
                    cached.payload, round_doc.type
                )
                return TestForCandidateResponse(
                    round_id=round_id,
                    type=round_doc.type,
                    test=sanitised,
                )

    # No round at all: degrade gracefully to demo content so the
    # frontend's "open the test link from a stale email" path renders
    # something instead of throwing.
    if round_doc is None:
        return _demo_test_response(round_id, type or "mcq")

    raise HTTPException(
        status_code=404, detail=f"Round {round_id} has no test content."
    )


def _is_demo_round_id(round_id: str) -> bool:
    """Return ``True`` for opaque ids that should serve demo content."""

    if not round_id:
        return True
    lower = round_id.lower()
    return lower.startswith(("demo", "sample", "stub"))


def _demo_test_response(
    round_id: str, round_type: RoundType
) -> TestForCandidateResponse:
    """Build a deterministic candidate-safe test for the demo flow."""

    from backend.api import agent_runners as _runners  # local to avoid cycle

    if round_type == "coding":
        payload = _runners._stub_coding_test(
            {"required_skills": ["Python"]}, f"demo-job-{round_id}", 2
        )
    else:
        payload = _runners._stub_mcq_test(f"demo-job-{round_id}", 5, 10)
    sanitised = _strip_test_for_candidate(payload, round_type)
    return TestForCandidateResponse(
        round_id=round_id,
        type=round_type,
        test=sanitised,
    )


@router.post("/{round_id}/submit-mcq")
async def submit_mcq(
    round_id: str,
    submission: MCQAnswerSubmission,
    background: BackgroundTasks,
    round_repo: RoundRepository = Depends(get_round_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    runners: Any = Depends(get_agent_runners),
) -> dict[str, Any]:
    """Persist an MCQ submission and run the deterministic grader."""

    round_doc = round_repo.get_by_id(round_id)
    if round_doc is None or round_doc.type != "mcq":
        raise HTTPException(
            status_code=404, detail=f"MCQ round {round_id} not found."
        )
    test = round_doc.raw_responses.get("test")
    if not test:
        raise HTTPException(
            status_code=404, detail=f"Round {round_id} has no test content."
        )
    response_payload = {
        "test_id": test["id"],
        "candidate_id": submission.candidate_id,
        "answers": submission.answers,
        "started_at": submission.started_at.isoformat(),
        "submitted_at": submission.submitted_at.isoformat(),
        "time_spent_seconds": submission.time_spent_seconds,
    }
    result = runners.grade_mcq(test, response_payload)
    round_repo.update(
        round_id,
        {
            "status": "completed",
            "score": float(result.get("score", 0.0)),
            "passed": bool(result.get("passed", False)),
            "decision": (
                "shortlisted" if result.get("passed") else "rejected"
            ),
            "decision_reason": result.get("decision_reason", ""),
            "raw_responses": {"test": test, "response": response_payload, "result": result},
            "completed_at": datetime.now(tz=timezone.utc).isoformat(),
        },
    )

    application = application_repo.get_by_id(round_doc.application_id)
    if application is not None:
        application_repo.update(
            round_doc.application_id,
            {
                "status": (
                    "mcq_passed" if result.get("passed") else "mcq_failed"
                ),
            },
        )

    # Fire-and-forget notification.
    candidate = candidate_repo.get_by_id(submission.candidate_id)
    job = (
        job_repo.get_by_id(application.job_id)
        if application is not None
        else None
    )
    if candidate is not None and job is not None:
        background.add_task(
            runners.notify_candidate,
            {
                "candidate_id": candidate.id,
                "candidate_name": candidate.name,
                "candidate_email": candidate.email,
                "job_id": job.id,
                "job_title": job.title,
                "round_type": "mcq",
                "round_score": result.get("score"),
                "decision": (
                    "shortlisted" if result.get("passed") else "rejected"
                ),
            },
        )
    return {"round_id": round_id, "result": result}


# ---------------------------------------------------------------------------
# Coding
# ---------------------------------------------------------------------------


@router.post(
    "/{application_id}/generate-coding",
    response_model=GenerateCodingResponse,
    status_code=201,
)
async def generate_coding(
    application_id: str,
    request: GenerateCodingRequest,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
    runners: Any = Depends(get_agent_runners),
) -> GenerateCodingResponse:
    """Generate a coding test and persist a Round."""

    ctx = _refined_jd_for_application(
        application_id, application_repo, job_repo, refined_jd_repo
    )
    if ctx is None:
        raise HTTPException(
            status_code=404,
            detail=f"Application {application_id} or its job/refined JD missing.",
        )
    application, refined_jd = ctx
    test = await runners.generate_coding_test(
        refined_jd,
        job_id=application.job_id,
        num_problems=request.num_problems,
    )
    round_doc = Round(
        application_id=application_id,
        round_number=_ROUND_NUMBER["coding"],
        type="coding",
        status="scheduled",
        max_score=100.0,
        raw_responses={"test": test},
    )
    round_id = round_repo.create(round_doc)
    return GenerateCodingResponse(
        round_id=round_id,
        test_id=test["id"],
        num_problems=request.num_problems,
    )


@router.post("/{round_id}/submit-coding")
async def submit_coding(
    round_id: str,
    submission: CodingRoundSubmission,
    background: BackgroundTasks,
    round_repo: RoundRepository = Depends(get_round_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    runners: Any = Depends(get_agent_runners),
) -> dict[str, Any]:
    """Run candidate code through Judge0 and persist the aggregated result."""

    round_doc = round_repo.get_by_id(round_id)
    if round_doc is None or round_doc.type != "coding":
        raise HTTPException(
            status_code=404, detail=f"Coding round {round_id} not found."
        )
    test = round_doc.raw_responses.get("test")
    if not test:
        raise HTTPException(
            status_code=404, detail=f"Round {round_id} has no test content."
        )
    submitted_at = submission.submitted_at.isoformat()
    submission_dicts = [
        {
            "problem_id": entry.problem_id,
            "candidate_id": submission.candidate_id,
            "language": entry.language,
            "code": entry.code,
            "submitted_at": submitted_at,
        }
        for entry in submission.submissions
    ]
    result = await runners.grade_coding_submission(test, submission_dicts)

    round_repo.update(
        round_id,
        {
            "status": "completed",
            "score": float(result.get("aggregate_score", 0.0)),
            "passed": bool(result.get("passed", False)),
            "decision": (
                "shortlisted" if result.get("passed") else "rejected"
            ),
            "decision_reason": result.get("decision_reason", ""),
            "raw_responses": {
                "test": test,
                "submissions": submission_dicts,
                "result": result,
            },
            "completed_at": datetime.now(tz=timezone.utc).isoformat(),
        },
    )

    application = application_repo.get_by_id(round_doc.application_id)
    if application is not None:
        application_repo.update(
            round_doc.application_id,
            {
                "status": (
                    "coding_passed" if result.get("passed") else "coding_failed"
                ),
            },
        )

    candidate = candidate_repo.get_by_id(submission.candidate_id)
    job = (
        job_repo.get_by_id(application.job_id)
        if application is not None
        else None
    )
    if candidate is not None and job is not None:
        background.add_task(
            runners.notify_candidate,
            {
                "candidate_id": candidate.id,
                "candidate_name": candidate.name,
                "candidate_email": candidate.email,
                "job_id": job.id,
                "job_title": job.title,
                "round_type": "coding",
                "round_score": result.get("aggregate_score"),
                "decision": (
                    "shortlisted" if result.get("passed") else "rejected"
                ),
            },
        )
    return {"round_id": round_id, "result": result}


# ---------------------------------------------------------------------------
# Cheat detection
# ---------------------------------------------------------------------------


@router.post("/{round_id}/cheat-events")
async def post_cheat_events(
    round_id: str,
    batch: CheatEventsBatch,
    background: BackgroundTasks,
    round_repo: RoundRepository = Depends(get_round_repo),
    cheat_flag_repo: CheatFlagRepository = Depends(get_cheat_flag_repo),
    runners: Any = Depends(get_agent_runners),
) -> dict[str, Any]:
    """Persist a batch of cheating signals; optionally aggregate them."""

    round_doc = round_repo.get_by_id(round_id)
    if round_doc is None:
        raise HTTPException(status_code=404, detail=f"Round {round_id} not found.")

    persisted = 0
    severity_by_type = {
        "tab_switch": "low",
        "window_blur": "low",
        "fullscreen_exit": "medium",
        "copy_detected": "medium",
        "paste_detected": "high",
        "right_click": "low",
        "dev_tools_open": "high",
        "unusual_typing_burst": "medium",
        "face_not_visible": "high",
        "multiple_faces": "high",
        "no_audio_detected": "low",
    }
    for ev in batch.events:
        try:
            flag = CheatFlag(
                round_id=round_id,
                candidate_id=ev.candidate_id,
                type=ev.type if ev.type in {
                    "tab_switch", "copy_paste", "face_not_visible",
                    "multiple_faces", "unusual_typing", "fullscreen_exit",
                    "external_screen_detected",
                } else "tab_switch",
                severity=severity_by_type.get(ev.type, "low"),  # type: ignore[arg-type]
                timestamp=ev.timestamp,
                raw_data=ev.details,
            )
            cheat_flag_repo.create(flag)
            persisted += 1
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Failed to persist cheat event %r: %r", ev.type, exc)

    aggregate: dict[str, Any] | None = None
    if batch.aggregate and batch.events:
        events_payload = [
            {
                "type": e.type,
                "timestamp": e.timestamp.isoformat(),
                "candidate_id": e.candidate_id,
                "details": e.details,
            }
            for e in batch.events
        ]
        aggregate = await runners.aggregate_cheat_flags(
            round_id, batch.events[0].candidate_id, events_payload
        )

    return {"round_id": round_id, "persisted": persisted, "aggregate": aggregate}


@router.post("/{round_id}/cheat-frame")
async def analyze_webcam_frame(
    round_id: str,
    request: CheatFrameRequest,
    round_repo: RoundRepository = Depends(get_round_repo),
    runners: Any = Depends(get_agent_runners),
) -> dict[str, Any]:
    """Analyse a single base64-encoded webcam frame and return the verdict."""

    round_doc = round_repo.get_by_id(round_id)
    if round_doc is None:
        raise HTTPException(status_code=404, detail=f"Round {round_id} not found.")
    analysis = await runners.analyze_webcam_frame(request.frame_b64)
    return {"round_id": round_id, "candidate_id": request.candidate_id, "analysis": analysis}


# ---------------------------------------------------------------------------
# Interview scheduling
# ---------------------------------------------------------------------------


@router.post(
    "/{application_id}/schedule-interview",
    response_model=SchedulingResponse,
    status_code=201,
)
async def schedule_interview(
    application_id: str,
    request: SchedulingRequest,
    background: BackgroundTasks,
    application_repo: ApplicationRepository = Depends(get_application_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    job_repo: JobRepository = Depends(get_job_repo),
    runners: Any = Depends(get_agent_runners),
) -> SchedulingResponse:
    """Book an interview slot via the Scheduler agent and persist the round."""

    application = application_repo.get_by_id(application_id)
    if application is None:
        raise HTTPException(
            status_code=404, detail=f"Application {application_id} not found."
        )
    booking_request = {
        "application_id": application_id,
        "candidate_id": request.candidate_id,
        "candidate_email": request.candidate_email,
        "interviewer_email": request.interviewer_email,
        "preferred_at": (
            request.preferred_at.isoformat() if request.preferred_at else None
        ),
        "duration_minutes": request.duration_minutes,
    }
    booking = await runners.schedule_interview(booking_request)
    scheduled_at = datetime.fromisoformat(booking["scheduled_at"])

    round_doc = Round(
        application_id=application_id,
        round_number=_ROUND_NUMBER[request.round_type],
        type=request.round_type,
        status="scheduled",
        scheduled_at=scheduled_at,
        raw_responses={"booking": booking},
    )
    round_id = round_repo.create(round_doc)

    # Notify the candidate in the background so the HTTP response returns fast.
    candidate = candidate_repo.get_by_id(request.candidate_id)
    job = job_repo.get_by_id(application.job_id)
    if candidate is not None and job is not None:
        background.add_task(
            runners.notify_candidate,
            {
                "candidate_id": candidate.id,
                "candidate_name": candidate.name,
                "candidate_email": request.candidate_email,
                "job_id": job.id,
                "job_title": job.title,
                "round_type": request.round_type,
                "decision": "interview_scheduled",
                "next_round_url": booking.get("meeting_url"),
                "next_round_datetime": booking["scheduled_at"],
            },
        )

    return SchedulingResponse(
        round_id=round_id,
        scheduled_at=scheduled_at,
        meeting_url=booking["meeting_url"],
        calendar_event_id=booking["calendar_event_id"],
        interviewer_email=booking["interviewer_email"],
    )


__all__: list[str] = ["router"]
