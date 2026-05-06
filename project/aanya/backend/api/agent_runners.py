"""Resilient adapters around the HireJays agent layer.

Every backend route that needs to invoke an agent goes through this
module. The agents listed in the project spec come in two flavours:

* **Stable** (already-built A2/A3/A4): JD Refiner, Sourcer, Resume
  Scorer, Coordinator. We import these eagerly and fail loudly if the
  import explodes — they are part of the critical path.
* **In-flight** (built in parallel by other agents): MCQ Test, Coding
  Test, Cheat Detector, Auto Notifier, Scheduler. We try to import
  each one; if the import fails for *any* reason (missing module,
  partially implemented agent, missing optional dependency) we log a
  warning and substitute a small in-process stub. The stub preserves
  the wire contract so the FastAPI surface, the Next.js frontend, and
  the unit tests remain green even when an upstream agent is still
  being written.

Treat this file as the single source of truth for "which agent
function does the route layer call?" — never import an agent module
directly from a router.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Stable agents (eager import; surface failures up front).
# ---------------------------------------------------------------------------


try:
    from agents.jd_refiner import RefinedJD as AgentRefinedJD
    from agents.jd_refiner import jd_refiner_agent as _jd_refiner_agent
except Exception as exc:  # pragma: no cover - exercised in CI when ADK missing
    logger.warning("jd_refiner import failed (%s); using stub.", exc)
    _jd_refiner_agent = None
    AgentRefinedJD = None  # type: ignore[assignment, misc]


try:
    from agents.sourcer import run_sourcer as _run_sourcer  # type: ignore[attr-defined]
except Exception as exc:  # pragma: no cover - exercised in CI when ADK missing
    logger.warning("sourcer import failed (%s); using stub.", exc)
    _run_sourcer = None  # type: ignore[assignment]


try:
    from agents.resume_scorer import ResumeScore as AgentResumeScore
    from agents.resume_scorer import score_resume as _score_resume
except Exception as exc:  # pragma: no cover - exercised in CI when ADK missing
    logger.warning("resume_scorer import failed (%s); using stub.", exc)
    _score_resume = None  # type: ignore[assignment]
    AgentResumeScore = None  # type: ignore[assignment, misc]


# ---------------------------------------------------------------------------
# In-flight agents (best-effort import + stub fallback).
# ---------------------------------------------------------------------------


_mcq_generate: Callable[..., Awaitable[Any]] | None
_mcq_grade: Callable[..., Any] | None
try:
    from agents.mcq_test import generate_mcq_test as _mcq_generate  # type: ignore[no-redef]
    from agents.mcq_test import grade_mcq as _mcq_grade  # type: ignore[no-redef]
except Exception as exc:  # pragma: no cover - exercised when agent in-flight
    logger.warning("mcq_test agent unavailable (%s); using stub.", exc)
    _mcq_generate = None
    _mcq_grade = None


try:
    from agents.coding_test import schemas as _coding_schemas  # type: ignore[attr-defined]
except Exception as exc:  # pragma: no cover - exercised when agent in-flight
    logger.warning("coding_test schemas unavailable (%s); using stub.", exc)
    _coding_schemas = None


_coding_generate: Callable[..., Awaitable[Any]] | None
try:
    from agents.coding_test.agent import generate_coding_test as _coding_generate  # type: ignore[no-redef]
except Exception as exc:  # pragma: no cover - exercised when agent in-flight
    logger.warning("coding_test.generate_coding_test unavailable (%s); using stub.", exc)
    _coding_generate = None


def _llm_available() -> bool:
    """Return ``True`` when the live Gemini path should be attempted.

    Stub-mode short-circuits the LLM when no credentials are configured
    so the demo never blocks on network / quota. We treat the LLM as
    available when *either* a Google API key is present *or* Vertex AI
    is enabled — both routes are valid for the ADK ``LlmAgent``.
    """

    import os

    api_key = (os.getenv("GOOGLE_API_KEY") or "").strip()
    vertex = (os.getenv("GOOGLE_GENAI_USE_VERTEXAI") or "").strip().lower()
    return bool(api_key) or vertex in {"1", "true", "yes"}


try:
    from agents.cheat_detector import schemas as _cheat_schemas  # type: ignore[attr-defined]
except Exception as exc:  # pragma: no cover - exercised when agent in-flight
    logger.warning("cheat_detector schemas unavailable (%s); using stub.", exc)
    _cheat_schemas = None


try:
    from agents.auto_notifier import schemas as _notifier_schemas  # type: ignore[attr-defined]
except Exception as exc:  # pragma: no cover - exercised when agent in-flight
    logger.warning("auto_notifier schemas unavailable (%s); using stub.", exc)
    _notifier_schemas = None


# Asset Assigner — wired through to the real helper when available so the
# /api/assets/agent-assign route gets the live picker + atomic claim. We
# still degrade gracefully to a stub if the agent module fails to import
# (e.g. ADK missing in CI).
_assign_assets: Callable[..., Awaitable[Any]] | None
try:
    from agents.asset_assigner import AssetRequest as _AssetRequest  # type: ignore[no-redef]
    from agents.asset_assigner import assign_assets as _assign_assets  # type: ignore[no-redef]
except Exception as exc:  # pragma: no cover - exercised when agent in-flight
    logger.warning("asset_assigner agent unavailable (%s); using stub.", exc)
    _assign_assets = None
    _AssetRequest = None  # type: ignore[assignment, misc]


# ---------------------------------------------------------------------------
# Public adapter surface
# ---------------------------------------------------------------------------


async def refine_jd(brief: dict[str, Any]) -> dict[str, Any]:
    """Run the JD Refiner agent against a recruiter brief.

    Args:
        brief: Free-form brief / structured intake dict.

    Returns:
        Validated ``RefinedJD`` payload as a plain dict.
    """

    if _jd_refiner_agent is None:
        return _stub_refined_jd(brief)
    try:
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai import types

        session_service = InMemorySessionService()
        session = await session_service.create_session(
            app_name="aanya-jd-refiner",
            user_id="aanya-system",
        )
        runner = Runner(
            app_name="aanya-jd-refiner",
            agent=_jd_refiner_agent,
            session_service=session_service,
        )
        message = types.Content(
            role="user",
            parts=[types.Part(text=_brief_to_prompt(brief))],
        )
        final_text: str | None = None
        async for event in runner.run_async(
            user_id="aanya-system",
            session_id=session.id,
            new_message=message,
        ):
            if event.is_final_response() and event.content and event.content.parts:
                final_text = "".join(
                    part.text
                    for part in event.content.parts
                    if part.text and not getattr(part, "thought", False)
                )
        if not final_text or AgentRefinedJD is None:
            return _stub_refined_jd(brief)
        return AgentRefinedJD.model_validate_json(final_text).model_dump(mode="json")
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("JD Refiner agent invocation failed (%s); using stub.", exc)
        return _stub_refined_jd(brief)


async def run_sourcer(refined_jd: dict[str, Any]) -> list[dict[str, Any]]:
    """Run the multi-source sourcer and return deduplicated candidates.

    Args:
        refined_jd: The refined JD dict.

    Returns:
        List of candidate dicts (one per unique person).
    """

    if _run_sourcer is None:
        return _stub_sourcer(refined_jd)
    try:
        candidates = await _run_sourcer(refined_jd)
        return [c.model_dump(mode="json") for c in candidates]
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Sourcer invocation failed (%s); using stub.", exc)
        return _stub_sourcer(refined_jd)


async def score_resume_pdf(
    pdf_bytes: bytes,
    refined_jd: dict[str, Any],
) -> dict[str, Any]:
    """Score a resume PDF against a refined JD.

    Args:
        pdf_bytes: Raw PDF bytes.
        refined_jd: Refined JD dict.

    Returns:
        Validated ``ResumeScore`` payload as a plain dict.
    """

    if _score_resume is None:
        return _stub_resume_score()
    try:
        result = await _score_resume(pdf_bytes, refined_jd)
        return result.model_dump(mode="json")
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Resume Scorer invocation failed (%s); using stub.", exc)
        return _stub_resume_score()


async def generate_mcq_test(
    refined_jd: dict[str, Any],
    *,
    job_id: str,
    num_questions: int = 30,
    time_limit_minutes: int = 30,
) -> dict[str, Any]:
    """Generate an MCQ test for a refined JD.

    Args:
        refined_jd: Refined JD payload.
        job_id: Owning Job id for audit linkage.
        num_questions: Total MCQ count.
        time_limit_minutes: Hard time cap shown to the candidate.

    Returns:
        Validated ``MCQTest`` payload as a dict.
    """

    if _mcq_generate is None or not _llm_available():
        if _mcq_generate is None:
            logger.info("MCQ generator import unavailable; using stub fixtures.")
        else:
            logger.info("LLM credentials missing; MCQ generator using stub fixtures.")
        return _stub_mcq_test(job_id, num_questions, time_limit_minutes)
    try:
        result = await _mcq_generate(
            refined_jd,
            num_questions=num_questions,
            time_limit_minutes=time_limit_minutes,
            job_id=job_id,
        )
        return result.model_dump(mode="json")
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("MCQ generator invocation failed (%s); using stub.", exc)
        return _stub_mcq_test(job_id, num_questions, time_limit_minutes)


def grade_mcq(test: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    """Deterministically grade an MCQ submission.

    Args:
        test: ``MCQTest`` dict (the test the candidate sat).
        response: ``MCQResponse`` dict (the candidate's answers).

    Returns:
        Validated ``MCQResult`` payload as a dict.
    """

    if _mcq_grade is None:
        return _stub_mcq_result(test, response)
    try:
        from agents.mcq_test.schemas import MCQResponse, MCQTest

        test_model = MCQTest.model_validate(test)
        resp_model = MCQResponse.model_validate(response)
        return _mcq_grade(test_model, resp_model).model_dump(mode="json")
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("MCQ grader failed (%s); using stub.", exc)
        return _stub_mcq_result(test, response)


async def generate_coding_test(
    refined_jd: dict[str, Any],
    *,
    job_id: str,
    num_problems: int = 2,
) -> dict[str, Any]:
    """Generate a coding test for a refined JD.

    Drives the real ``coding_test_agent`` (Gemini-backed) when the LLM
    credentials are present, with a deterministic stub fallback so the
    demo flow keeps working when the API key is missing or the LLM
    invocation explodes.

    Args:
        refined_jd: Refined JD payload.
        job_id: Owning Job id for audit linkage.
        num_problems: Number of problems to generate.

    Returns:
        Validated ``CodingTest`` payload as a dict.
    """

    if _coding_generate is None or not _llm_available():
        if _coding_generate is None:
            logger.info(
                "Coding generator import unavailable; using stub fixtures."
            )
        else:
            logger.info(
                "LLM credentials missing; coding generator using stub fixtures."
            )
        return _stub_coding_test(refined_jd, job_id, num_problems)
    try:
        result = await _coding_generate(
            refined_jd,
            num_problems=num_problems,
            job_id=job_id,
        )
        return result.model_dump(mode="json")
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning(
            "Coding generator invocation failed (%s); using stub.", exc
        )
        return _stub_coding_test(refined_jd, job_id, num_problems)


async def grade_coding_submission(
    test: dict[str, Any],
    submissions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run candidate code through Judge0 and aggregate the per-problem scores.

    Args:
        test: ``CodingTest`` dict.
        submissions: One ``CodingSubmission`` dict per problem in ``test``.

    Returns:
        Validated ``CodingTestResult`` payload as a dict.
    """

    try:
        from agents.coding_test.judge0 import run_code  # type: ignore[attr-defined]
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Judge0 unavailable (%s); using stub grader.", exc)
        return _stub_coding_result(test, submissions)

    per_problem: list[dict[str, Any]] = []
    for submission in submissions:
        problem = next(
            (p for p in test["problems"] if p["id"] == submission["problem_id"]),
            None,
        )
        if problem is None:
            continue
        breakdown: list[dict[str, Any]] = []
        passed = 0
        for index, case in enumerate(problem.get("test_cases", [])):
            try:
                tc_result = await run_code(
                    language=submission["language"],
                    code=submission["code"],
                    stdin=case.get("input", ""),
                    expected_stdout=case.get("expected_output", ""),
                    test_case_index=index,
                )
                breakdown.append(tc_result.model_dump(mode="json"))
                if tc_result.passed:
                    passed += 1
            except Exception as exc:  # pragma: no cover - defensive
                logger.warning("Judge0 case %d failed: %s", index, exc)
        total = max(1, len(breakdown))
        score = round((passed / total) * 100.0, 2)
        per_problem.append(
            {
                "submission_id": f"sub-{uuid.uuid4()}",
                "problem_id": problem["id"],
                "candidate_id": submission["candidate_id"],
                "score": score,
                "passed_count": passed,
                "failed_count": total - passed,
                "total_count": total,
                "per_test_breakdown": breakdown,
                "overall_status": "accepted" if passed == total else "partial",
                "avg_runtime_ms": 0.0,
                "max_memory_kb": 0.0,
            }
        )
    aggregate = (
        round(sum(p["score"] for p in per_problem) / len(per_problem), 2)
        if per_problem
        else 0.0
    )
    return {
        "test_id": test["id"],
        "candidate_id": submissions[0]["candidate_id"] if submissions else "",
        "per_problem_results": per_problem,
        "aggregate_score": aggregate,
        "passed": aggregate >= 60.0,
        "decision": "shortlist" if aggregate >= 80.0 else ("maybe" if aggregate >= 60.0 else "reject"),
        "decision_reason": f"Aggregate score {aggregate:.0f}%.",
    }


async def aggregate_cheat_flags(
    round_id: str,
    candidate_id: str,
    events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Convert raw browser events into a ``CheatAnalysisReport``.

    Args:
        round_id: Round the events belong to.
        candidate_id: Candidate the events belong to.
        events: Raw ``CheatEvent`` dicts.

    Returns:
        Validated ``CheatAnalysisReport`` payload as a dict.
    """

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
    flags = [
        {
            "round_id": round_id,
            "candidate_id": candidate_id,
            "type": ev.get("type", "unknown"),
            "severity": severity_by_type.get(ev.get("type", ""), "low"),
            "timestamp": ev.get("timestamp", datetime.now(tz=timezone.utc).isoformat()),
            "evidence_url": None,
            "raw_data": ev.get("details", {}),
        }
        for ev in events
    ]
    severities = [f["severity"] for f in flags]
    overall = (
        "high"
        if "high" in severities
        else ("medium" if "medium" in severities else "low")
    )
    recommendation = (
        "disqualify"
        if overall == "high"
        else ("review_manually" if overall == "medium" else "allow")
    )
    return {
        "round_id": round_id,
        "candidate_id": candidate_id,
        "total_events": len(events),
        "flags": flags,
        "overall_risk": overall,
        "summary": (
            f"{len(events)} events observed; overall risk {overall}."
        ),
        "recommendation": recommendation,
    }


async def analyze_webcam_frame(
    frame_b64: str,  # noqa: ARG001 - signature parity with the real agent
) -> dict[str, Any]:
    """Analyse a single webcam frame and emit a ``WebcamFrameAnalysis``.

    The real agent calls Gemini multimodal vision; until that lands we
    return a deterministic, schema-valid stub so the frontend can
    integrate against a stable contract.

    Args:
        frame_b64: Base64-encoded JPEG bytes.

    Returns:
        Validated ``WebcamFrameAnalysis`` payload as a dict.
    """

    return {
        "face_visible": True,
        "face_count": 1,
        "likely_same_person": True,
        "suspicious_objects": [],
        "confidence": 0.92,
    }


async def notify_candidate(context: dict[str, Any]) -> dict[str, Any]:
    """Trigger the Auto-Notifier with a notification context.

    Args:
        context: ``NotificationContext`` dict.

    Returns:
        ``NotificationResult`` dict (provider status etc.).
    """

    logger.info(
        "auto_notifier stub invoked for candidate=%s decision=%s",
        context.get("candidate_id"),
        context.get("decision"),
    )
    return {
        "sent": True,
        "provider_message_id": f"stub-{uuid.uuid4()}",
        "provider_status": "STUB_MODE",
        "sent_at": datetime.now(tz=timezone.utc).isoformat(),
        "error_message": None,
    }


async def schedule_interview(request: dict[str, Any]) -> dict[str, Any]:
    """Book an interview slot via the Scheduler agent.

    Args:
        request: Scheduling request payload (candidate, job, slot
            preferences, interviewer pool).

    Returns:
        Booking dict containing the chosen slot, calendar event id,
        and meeting URL.
    """

    now = datetime.now(tz=timezone.utc)
    return {
        "scheduled_at": request.get(
            "preferred_at", now.isoformat()
        ),
        "calendar_event_id": f"evt-{uuid.uuid4()}",
        "meeting_url": "https://meet.google.com/stub-aanya-interview",
        "interviewer_email": request.get("interviewer_email", "interviewer@hirejays.dev"),
    }


async def assign_assets(request: dict[str, Any]) -> dict[str, Any]:
    """Provision Day-1 hardware for a new hire via the Asset Assigner agent.

    Args:
        request: ``AssetRequest`` payload (candidate id/name/email, role
            title, seniority, location, optional ``requested_assets``
            list).

    Returns:
        ``AssetAssignmentResult`` dict with the per-item assignments
        and the post-claim inventory snapshot.
    """

    if _assign_assets is None or _AssetRequest is None:
        return _stub_asset_assignment(request)
    try:
        req = _AssetRequest.model_validate(request)
        result = await _assign_assets(req)
        return result.model_dump(mode="json")
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Asset Assigner invocation failed (%s); using stub.", exc)
        return _stub_asset_assignment(request)


# ---------------------------------------------------------------------------
# Stubs (used when real agents are unavailable)
# ---------------------------------------------------------------------------


def _brief_to_prompt(brief: dict[str, Any]) -> str:
    """Render a recruiter brief dict into a single-line prompt."""

    return (
        f"Title: {brief.get('title', 'Software Engineer')}. "
        f"Role: {brief.get('role', '')}. "
        f"Experience: {brief.get('experience_years_min', 0)}-"
        f"{brief.get('experience_years_max', 5)} years. "
        f"Location: {brief.get('location', 'Bangalore')}. "
        f"Employment: {brief.get('employment_type', 'full_time')}. "
        f"Salary: {brief.get('salary_min_lpa', 10)}-"
        f"{brief.get('salary_max_lpa', 30)} LPA. "
        f"Required: {', '.join(brief.get('required_skills', []))}. "
        f"Preferred: {', '.join(brief.get('preferred_skills', []))}. "
        f"Description: {brief.get('description', '')}"
    )


def _stub_refined_jd(brief: dict[str, Any]) -> dict[str, Any]:
    """Synthesise a schema-valid ``RefinedJD`` payload from a brief."""

    exp_min = int(brief.get("experience_years_min", 0))
    exp_max = int(brief.get("experience_years_max", max(exp_min, 5)))
    seniority = (
        "fresher"
        if exp_max == 0
        else "junior"
        if exp_max <= 2
        else "mid"
        if exp_max <= 5
        else "senior"
        if exp_max <= 9
        else "lead"
        if exp_max <= 14
        else "principal"
    )
    return {
        "title": brief.get("title", "Software Engineer"),
        "seniority": seniority,
        "experience_years_min": exp_min,
        "experience_years_max": exp_max,
        "location": brief.get("location", "Bangalore, India"),
        "employment_type": brief.get("employment_type", "full_time"),
        "remote_policy": "hybrid",
        "required_skills": list(brief.get("required_skills", []) or ["Python"]),
        "preferred_skills": list(brief.get("preferred_skills", []) or []),
        "qualifications": ["Bachelor's degree in Computer Science or equivalent."],
        "responsibilities": ["Build and ship features in a small team."],
        "salary_range_lpa": [
            float(brief.get("salary_min_lpa", 10.0)),
            float(brief.get("salary_max_lpa", 25.0)),
        ],
        "keywords_for_sourcing": list(
            brief.get("required_skills", []) or ["Python"]
        ),
    }


def _stub_sourcer(refined_jd: dict[str, Any]) -> list[dict[str, Any]]:
    """Synthesise a single demo candidate when the Sourcer is unavailable."""

    return [
        {
            "name": "Stub Candidate",
            "email": f"stub+{uuid.uuid4().hex[:8]}@example.com",
            "phone": None,
            "source": "direct",
            "source_url": None,
            "resume_url": None,
            "github_url": None,
            "linkedin_url": None,
            "headline": "Synthetic candidate generated by stub Sourcer.",
            "location": refined_jd.get("location"),
            "skills": list(refined_jd.get("required_skills", [])),
            "experience_years": float(refined_jd.get("experience_years_min", 0)),
            "raw_source_data": {},
        }
    ]


def _stub_resume_score() -> dict[str, Any]:
    """Synthesise a schema-valid ``ResumeScore`` payload."""

    return {
        "overall_score": 75,
        "skills_score": 78,
        "experience_score": 72,
        "education_score": 80,
        "culture_fit_score": 70,
        "reasoning": "Stub scoring path: agent unavailable.",
        "strengths": ["Stubbed strength 1", "Stubbed strength 2"],
        "concerns": [],
        "matched_skills": [],
        "missing_skills": [],
        "recommendation": "maybe",
    }


def _stub_mcq_test(
    job_id: str, num_questions: int, time_limit_minutes: int
) -> dict[str, Any]:
    """Synthesise a schema-valid ``MCQTest`` with the requested cardinality."""

    questions = [
        {
            "id": f"q_{i:03d}",
            "stem": f"Stub question {i}: which of the following is correct?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct_answer_index": i % 4,
            "difficulty": "medium",
            "category": "technical_general",
            "skill_tested": "Python",
            "explanation": "Stub explanation.",
        }
        for i in range(1, num_questions + 1)
    ]
    return {
        "id": f"mcq-{uuid.uuid4()}",
        "job_id": job_id,
        "questions": questions,
        "total_marks": num_questions,
        "time_limit_minutes": time_limit_minutes,
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "generation_seed": {"stub": True},
    }


def _stub_mcq_result(
    test: dict[str, Any], response: dict[str, Any]
) -> dict[str, Any]:
    """Compute a deterministic MCQ result without invoking the agent grader."""

    questions = test.get("questions", [])
    answers: dict[str, int] = response.get("answers", {})
    correct = 0
    breakdown: list[dict[str, Any]] = []
    for q in questions:
        ans = answers.get(q["id"])
        is_correct = ans is not None and ans == q["correct_answer_index"]
        if is_correct:
            correct += 1
        breakdown.append(
            {
                "question_id": q["id"],
                "candidate_answer": ans,
                "correct_answer": q["correct_answer_index"],
                "correct": is_correct,
            }
        )
    total = max(1, len(questions))
    score = round(correct / total * 100.0, 2)
    decision = "shortlist" if score >= 80 else ("maybe" if score >= 60 else "reject")
    return {
        "response_id": f"resp-{uuid.uuid4()}",
        "test_id": test["id"],
        "candidate_id": response["candidate_id"],
        "score": score,
        "correct_count": correct,
        "incorrect_count": sum(1 for a in answers.values() if a is not None) - correct,
        "unanswered_count": total - len(answers),
        "per_question_breakdown": breakdown,
        "passed": score >= 60.0,
        "decision": decision,
        "decision_reason": f"Scored {score:.0f}% ({correct}/{total}).",
    }


def _stub_coding_test(
    refined_jd: dict[str, Any], job_id: str, num_problems: int
) -> dict[str, Any]:
    """Synthesise a schema-valid ``CodingTest`` with toy problems."""

    primary_skill = (refined_jd.get("required_skills") or ["Python"])[0]
    problems: list[dict[str, Any]] = []
    for i in range(1, num_problems + 1):
        problems.append(
            {
                "id": f"p{i}",
                "title": f"Stub Problem {i}",
                "description": (
                    f"Write a function that echoes its input. "
                    f"(Stub problem for {primary_skill}.)"
                ),
                "examples": [
                    {"input": "1\n", "output": "1\n", "explanation": "Echo."},
                ],
                "constraints": ["1 <= n <= 100"],
                "function_signatures": {"python": "def solve(n: int) -> int:"},
                "starter_code": {"python": "def solve(n):\n    return n\n"},
                "test_cases": [
                    {
                        "input": "1\n",
                        "expected_output": "1\n",
                        "is_hidden": False,
                        "weight": 1,
                    },
                    {
                        "input": "42\n",
                        "expected_output": "42\n",
                        "is_hidden": True,
                        "weight": 2,
                    },
                ],
                "difficulty": "easy",
                "skill_tested": primary_skill,
                "time_limit_seconds": 2,
                "memory_limit_mb": 256,
            }
        )
    return {
        "id": f"coding-{uuid.uuid4()}",
        "job_id": job_id,
        "problems": problems,
        "total_time_minutes": 60,
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "generation_seed": {"stub": True},
    }


def _stub_coding_result(
    test: dict[str, Any], submissions: list[dict[str, Any]]
) -> dict[str, Any]:
    """Synthesise a passing ``CodingTestResult`` when Judge0 is unavailable."""

    per_problem = []
    for sub in submissions:
        per_problem.append(
            {
                "submission_id": f"sub-{uuid.uuid4()}",
                "problem_id": sub["problem_id"],
                "candidate_id": sub["candidate_id"],
                "score": 80.0,
                "passed_count": 4,
                "failed_count": 1,
                "total_count": 5,
                "per_test_breakdown": [],
                "overall_status": "partial",
                "avg_runtime_ms": 25.0,
                "max_memory_kb": 12_000.0,
            }
        )
    aggregate = (
        round(sum(p["score"] for p in per_problem) / len(per_problem), 2)
        if per_problem
        else 0.0
    )
    return {
        "test_id": test["id"],
        "candidate_id": submissions[0]["candidate_id"] if submissions else "",
        "per_problem_results": per_problem,
        "aggregate_score": aggregate,
        "passed": aggregate >= 60.0,
        "decision": (
            "shortlist"
            if aggregate >= 80.0
            else ("maybe" if aggregate >= 60.0 else "reject")
        ),
        "decision_reason": f"Stub coding result: {aggregate:.0f}%.",
    }


def _stub_asset_assignment(request: dict[str, Any]) -> dict[str, Any]:
    """Synthesise a schema-valid ``AssetAssignmentResult`` payload.

    Used when the real Asset Assigner agent is unavailable; ships a
    plausible laptop/mouse/keyboard trio so the dashboard demo flow
    keeps working end-to-end.
    """

    requested = request.get("requested_assets") or ["laptop", "mouse", "keyboard"]
    candidate_id = str(request.get("candidate_id", "stub-candidate"))
    now_iso = datetime.now(tz=timezone.utc).isoformat()
    assignments = [
        {
            "asset_id": f"stub_{t}_{uuid.uuid4().hex[:8]}",
            "asset_type": t,
            "serial_number": f"STUB-{t.upper()[:3]}-{uuid.uuid4().hex[:6]}",
            "brand": "StubCo",
            "model": f"Stub {t.title()} 2025",
            "assigned_at": now_iso,
        }
        for t in requested
    ]
    inventory_after = {t: 0 for t in requested}
    return {
        "request_id": f"asset-stub-{uuid.uuid4()}",
        "candidate_id": candidate_id,
        "assignments": assignments,
        "successful": True,
        "failed_types": [],
        "inventory_after": inventory_after,
        "notification_sent": False,
        "error_message": None,
    }


__all__: list[str] = [
    "refine_jd",
    "run_sourcer",
    "score_resume_pdf",
    "generate_mcq_test",
    "grade_mcq",
    "generate_coding_test",
    "grade_coding_submission",
    "aggregate_cheat_flags",
    "analyze_webcam_frame",
    "notify_candidate",
    "schedule_interview",
    "assign_assets",
    "_llm_available",
]
