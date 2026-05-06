"""``/api/demo`` router.

Owns demo / seeding endpoints used to reset state for live walkthroughs
and curl-driven smoke tests. The flagship handler
``POST /api/demo/seed-flow`` builds an end-to-end scenario (job +
refined JD + 5 candidates + applications + generated tests + a couple
of mock round results) and returns the ids the caller needs to drive
the rest of the flow.

These endpoints are safe to expose because they only ever *append* new
documents — no destructive resets — so running them against the live
demo project is non-destructive.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend.api.dependencies import (
    get_agent_runners,
    get_application_repo,
    get_candidate_repo,
    get_generated_test_repo,
    get_job_repo,
    get_refined_jd_repo,
    get_round_repo,
)
from backend.api.models import DemoSeedResponse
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
    Candidate,
    GeneratedTest,
    Job,
    RefinedJD,
    Round,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/demo", tags=["demo"])


# ---------------------------------------------------------------------------
# Seed fixtures
# ---------------------------------------------------------------------------


_SEED_JOB_TITLE = "Senior Python Developer"
_SEED_COMPANY = "Acme Tech"


_SEED_REFINED_JD: dict[str, Any] = {
    "title": _SEED_JOB_TITLE,
    "seniority": "senior",
    "experience_years_min": 5,
    "experience_years_max": 9,
    "location": "Bangalore, India",
    "employment_type": "full_time",
    "remote_policy": "hybrid",
    "required_skills": ["Python", "FastAPI", "PostgreSQL", "AWS"],
    "preferred_skills": ["Kubernetes", "GraphQL"],
    "qualifications": [
        "Bachelor's degree in Computer Science or equivalent.",
        "5+ years of experience building production Python services.",
    ],
    "responsibilities": [
        "Design and ship REST/GraphQL services in Python.",
        "Own observability, deployments and on-call rotations.",
        "Mentor mid-level engineers in code review.",
    ],
    "salary_range_lpa": [28.0, 48.0],
    "keywords_for_sourcing": ["Python", "FastAPI", "AWS", "PostgreSQL"],
}


# (name, email_local, source, skills, experience, status, current_round)
_SEED_CANDIDATES: list[tuple[str, str, str, list[str], float, ApplicationStatus, int]] = [
    ("Asha Rao",      "asha.rao",      "linkedin", ["Python", "FastAPI", "AWS"],          7.0, "mcq_pending",       0),
    ("Karan Mehta",   "karan.mehta",   "naukri",   ["Python", "Django", "PostgreSQL"],    6.0, "mcq_passed",        1),
    ("Priya Iyer",    "priya.iyer",    "github",   ["Python", "FastAPI", "Kubernetes"],   8.0, "coding_pending",    1),
    ("Rohan Singh",   "rohan.singh",   "linkedin", ["Python", "AWS", "GraphQL"],          9.0, "tech1_scheduled",   2),
    ("Neha Sharma",   "neha.sharma",   "direct",   ["Python", "FastAPI", "PostgreSQL"],   5.5, "tech2_scheduled",   3),
]


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post(
    "/seed-flow",
    response_model=DemoSeedResponse,
    status_code=201,
)
async def seed_flow(
    job_repo: JobRepository = Depends(get_job_repo),
    refined_jd_repo: RefinedJDRepository = Depends(get_refined_jd_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
    application_repo: ApplicationRepository = Depends(get_application_repo),
    round_repo: RoundRepository = Depends(get_round_repo),
    generated_test_repo: GeneratedTestRepository = Depends(get_generated_test_repo),
    runners: Any = Depends(get_agent_runners),
) -> DemoSeedResponse:
    """Build a full demo scenario in one call.

    Creates:
        * A ``RefinedJD`` for ``Senior Python Developer @ Acme Tech``.
        * A ``Job`` referencing that RefinedJD.
        * Cached MCQ + coding tests in ``generated_tests`` (real LLM
          when credentials are present, deterministic stubs otherwise).
        * Five candidates at progressive funnel stages.
        * An ``Application`` per candidate, with mock current_round /
          status set to span the funnel.
        * One ``Round`` per test-bearing stage so the
          ``GET /api/rounds/{round_id}/test`` endpoint has something to
          return for the seeded ids.

    Returns:
        A :class:`DemoSeedResponse` with the seeded ids the demo
        scripts (and curl examples in the README) consume.
    """

    refined_id = refined_jd_repo.create(RefinedJD.model_validate(_SEED_REFINED_JD))
    job_id = job_repo.create(
        Job(
            title=_SEED_JOB_TITLE,
            refined_jd_id=refined_id,
            recruiter_id="demo-recruiter",
            hiring_manager_id="demo-hm",
            status="open",
            salary_min_lpa=_SEED_REFINED_JD["salary_range_lpa"][0],
            salary_max_lpa=_SEED_REFINED_JD["salary_range_lpa"][1],
            location=_SEED_REFINED_JD["location"],
            openings_count=2,
        )
    )
    logger.info("demo.seed-flow created job=%s refined_jd=%s", job_id, refined_id)

    # Tests --------------------------------------------------------------
    refined_dict = refined_jd_repo.get_by_id(refined_id).model_dump(mode="json")  # type: ignore[union-attr]
    mcq_payload = await runners.generate_mcq_test(
        refined_dict, job_id=job_id, num_questions=10, time_limit_minutes=15
    )
    coding_payload = await runners.generate_coding_test(
        refined_dict, job_id=job_id, num_problems=2
    )
    used_stub = bool(
        (mcq_payload.get("generation_seed") or {}).get("stub")
        or (coding_payload.get("generation_seed") or {}).get("stub")
    )
    generated_test_repo.create(
        GeneratedTest(
            job_id=job_id,
            type="mcq",
            test_id=mcq_payload["id"],
            payload=mcq_payload,
            used_stub=used_stub,
        )
    )
    generated_test_repo.create(
        GeneratedTest(
            job_id=job_id,
            type="coding",
            test_id=coding_payload["id"],
            payload=coding_payload,
            used_stub=used_stub,
        )
    )

    # Candidates + applications + rounds ---------------------------------
    suffix = uuid.uuid4().hex[:6]
    candidates_out: list[dict[str, Any]] = []
    applications_out: list[dict[str, Any]] = []
    rounds_out: list[dict[str, Any]] = []
    for name, email_local, source, skills, experience, status, current_round in _SEED_CANDIDATES:
        candidate_id = candidate_repo.create(
            Candidate(
                name=name,
                email=f"{email_local}+demo-{suffix}@acmetech.example",
                source=source,  # type: ignore[arg-type]
                skills=skills,
                experience_years=experience,
                status=(
                    "interviewing"
                    if status.startswith("tech")
                    or status.startswith("hr")
                    else "testing"
                    if status.startswith(("mcq", "coding"))
                    else "new"
                ),
            )
        )
        candidates_out.append({"id": candidate_id, "name": name, "stage": status})

        application_id = application_repo.create(
            Application(
                job_id=job_id,
                candidate_id=candidate_id,
                status=status,
                current_round=current_round,
                resume_score=70.0 + (5.0 * current_round),
            )
        )
        applications_out.append(
            {
                "id": application_id,
                "candidate_id": candidate_id,
                "status": status,
                "current_round": current_round,
            }
        )

        # Attach a Round for any test-bearing stage so /api/rounds/{id}/test
        # has live content to return.
        for round_number, round_type, payload in (
            (1, "mcq", mcq_payload),
            (2, "coding", coding_payload),
        ):
            if current_round < round_number:
                continue
            round_id = round_repo.create(
                Round(
                    application_id=application_id,
                    round_number=round_number,
                    type=round_type,  # type: ignore[arg-type]
                    status=(
                        "completed" if current_round > round_number else "scheduled"
                    ),
                    score=78.0 if current_round > round_number else 0.0,
                    max_score=(
                        float(payload.get("total_marks", 10))
                        if round_type == "mcq"
                        else 100.0
                    ),
                    passed=current_round > round_number,
                    raw_responses={"test": payload},
                    decision=(
                        "shortlisted"
                        if current_round > round_number
                        else "pending"
                    ),
                    decision_reason=(
                        "Seeded mock result." if current_round > round_number else ""
                    ),
                )
            )
            rounds_out.append(
                {
                    "id": round_id,
                    "application_id": application_id,
                    "type": round_type,
                    "round_number": round_number,
                }
            )

    if not job_id:
        raise HTTPException(  # pragma: no cover - defensive
            status_code=500, detail="Failed to seed demo job."
        )

    return DemoSeedResponse(
        job_id=job_id,
        refined_jd_id=refined_id,
        mcq_test_id=mcq_payload["id"],
        coding_test_id=coding_payload["id"],
        candidates=candidates_out,
        applications=applications_out,
        rounds=rounds_out,
        used_stub=used_stub,
    )


# Allow callers that prefer to time-stamp via a header to keep the same
# response surface.
@router.get("/health", tags=["demo"])
async def demo_health() -> dict[str, Any]:
    """Lightweight probe so demo dashboards can show "demo ready"."""

    return {
        "status": "ok",
        "company": _SEED_COMPANY,
        "role": _SEED_JOB_TITLE,
        "checked_at": datetime.now(tz=timezone.utc).isoformat(),
    }


__all__: list[str] = ["router"]
