"""Pure-Python schema tests for ``backend.db.schema``.

These tests never touch Firestore. They exercise three things per model:

    1. A representative valid payload validates without error.
    2. At least one malformed payload is rejected with ``ValidationError``.
    3. UTC enforcement + future-timestamp guards live on the base class
       and are exercised once via :class:`Job` (any subclass would do).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from backend.db.schema import (
    Application,
    Asset,
    AuditEvent,
    AuditTrailEvent,
    Candidate,
    CheatFlag,
    Document,
    Job,
    Offer,
    RefinedJD,
    Round,
)

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


_NOW: datetime = datetime.now(tz=timezone.utc)


def _ts(offset_seconds: int = 0) -> datetime:
    """Return ``_NOW`` plus an offset, kept UTC-aware."""

    return _NOW + timedelta(seconds=offset_seconds)


# ---------------------------------------------------------------------------
# RefinedJD
# ---------------------------------------------------------------------------


def test_refined_jd_accepts_valid_payload() -> None:
    """Canonical RefinedJD payload should validate cleanly."""

    jd = RefinedJD.model_validate(
        {
            "title": "Python Backend Engineer",
            "seniority": "mid",
            "experience_years_min": 3,
            "experience_years_max": 5,
            "location": "Bangalore, India",
            "employment_type": "full_time",
            "remote_policy": "hybrid",
            "required_skills": ["Python", "FastAPI"],
            "preferred_skills": ["GCP"],
            "qualifications": ["B.E./B.Tech CS"],
            "responsibilities": ["Build APIs"],
            "salary_range_lpa": (14.0, 22.0),
            "keywords_for_sourcing": ["Python", "FastAPI"],
        }
    )
    assert jd.title == "Python Backend Engineer"
    assert jd.salary_range_lpa == (14.0, 22.0)


def test_refined_jd_rejects_inverted_salary_range() -> None:
    """Salary tuple must be ordered low-then-high."""

    with pytest.raises(ValidationError):
        RefinedJD.model_validate(
            {
                "title": "Engineer",
                "seniority": "mid",
                "experience_years_min": 3,
                "experience_years_max": 5,
                "location": "Bangalore",
                "employment_type": "full_time",
                "remote_policy": "hybrid",
                "salary_range_lpa": (22.0, 14.0),
            }
        )


def test_refined_jd_rejects_unknown_seniority() -> None:
    """``seniority`` is a closed Literal — bogus values must fail."""

    with pytest.raises(ValidationError):
        RefinedJD.model_validate(
            {
                "title": "Engineer",
                "seniority": "rockstar",  # invalid
                "experience_years_min": 3,
                "experience_years_max": 5,
                "location": "Bangalore",
                "employment_type": "full_time",
                "remote_policy": "hybrid",
                "salary_range_lpa": (14.0, 22.0),
            }
        )


# ---------------------------------------------------------------------------
# Job
# ---------------------------------------------------------------------------


def test_job_accepts_valid_payload() -> None:
    job = Job(
        title="Python Backend Engineer",
        refined_jd_id="jd_python_3yr_blr",
        recruiter_id="user_recruiter_priya",
        hiring_manager_id="user_hm_arjun",
        status="open",
        salary_min_lpa=14.0,
        salary_max_lpa=22.0,
        location="Bangalore, India",
        openings_count=2,
    )
    assert job.status == "open"
    assert job.openings_count == 2


def test_job_rejects_inverted_salary() -> None:
    with pytest.raises(ValidationError):
        Job(
            title="x",
            refined_jd_id="jd",
            recruiter_id="r",
            hiring_manager_id="h",
            salary_min_lpa=20.0,
            salary_max_lpa=10.0,
            location="Bangalore",
            openings_count=1,
        )


def test_job_rejects_naive_datetime() -> None:
    """Base validator must reject tz-naive datetimes."""

    with pytest.raises(ValidationError):
        Job(
            created_at=datetime(2026, 5, 5, 12, 0, 0),  # naive — no tzinfo
            updated_at=_ts(),
            title="x",
            refined_jd_id="jd",
            recruiter_id="r",
            hiring_manager_id="h",
            salary_min_lpa=14.0,
            salary_max_lpa=22.0,
            location="Bangalore",
            openings_count=1,
        )


def test_job_rejects_future_timestamp() -> None:
    """Timestamps more than 60s in the future must be rejected."""

    with pytest.raises(ValidationError):
        Job(
            created_at=_ts(offset_seconds=3600),
            updated_at=_ts(),
            title="x",
            refined_jd_id="jd",
            recruiter_id="r",
            hiring_manager_id="h",
            salary_min_lpa=14.0,
            salary_max_lpa=22.0,
            location="Bangalore",
            openings_count=1,
        )


def test_job_rejects_invalid_status_literal() -> None:
    with pytest.raises(ValidationError):
        Job(
            title="x",
            refined_jd_id="jd",
            recruiter_id="r",
            hiring_manager_id="h",
            status="hiring",  # type: ignore[arg-type]
            salary_min_lpa=14.0,
            salary_max_lpa=22.0,
            location="Bangalore",
            openings_count=1,
        )


# ---------------------------------------------------------------------------
# Candidate
# ---------------------------------------------------------------------------


def test_candidate_accepts_valid_payload() -> None:
    cand = Candidate(
        name="Aarav Sharma",
        email="aarav.sharma@example.com",
        source="linkedin",
        skills=["Python", "FastAPI"],
        experience_years=3.5,
    )
    assert cand.source == "linkedin"
    assert cand.status == "new"


def test_candidate_rejects_invalid_source() -> None:
    with pytest.raises(ValidationError):
        Candidate(
            name="x",
            email="x@example.com",
            source="indeed",  # type: ignore[arg-type]
        )


def test_candidate_rejects_negative_experience() -> None:
    with pytest.raises(ValidationError):
        Candidate(
            name="x",
            email="x@example.com",
            source="linkedin",
            experience_years=-1.0,
        )


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------


def test_application_accepts_valid_payload() -> None:
    app = Application(
        job_id="job_001",
        candidate_id="cand_001",
        status="mcq_pending",
        current_round=1,
        resume_score=82.5,
        scores={"round_001": 75.0},
        audit_trail=[
            AuditTrailEvent(
                actor="coordinator",
                action="created",
                timestamp=_ts(),
                note="seed",
            )
        ],
    )
    assert app.scores["round_001"] == 75.0
    assert app.audit_trail[0].actor == "coordinator"


def test_application_rejects_negative_resume_score() -> None:
    with pytest.raises(ValidationError):
        Application(
            job_id="job_001",
            candidate_id="cand_001",
            resume_score=-5.0,
        )


def test_application_rejects_resume_score_over_100() -> None:
    with pytest.raises(ValidationError):
        Application(
            job_id="job_001",
            candidate_id="cand_001",
            resume_score=120.0,
        )


def test_application_rejects_round_out_of_range() -> None:
    with pytest.raises(ValidationError):
        Application(
            job_id="job_001",
            candidate_id="cand_001",
            current_round=9,
        )


# ---------------------------------------------------------------------------
# Round
# ---------------------------------------------------------------------------


def test_round_accepts_valid_payload() -> None:
    rnd = Round(
        application_id="app_001",
        round_number=1,
        type="mcq",
        status="completed",
        score=85.0,
        max_score=100.0,
        passed=True,
        decision="shortlisted",
        decision_reason="Above threshold (>=70).",
        scheduled_at=_ts(),
        started_at=_ts(),
        completed_at=_ts(),
    )
    assert rnd.passed is True


def test_round_rejects_unknown_type() -> None:
    with pytest.raises(ValidationError):
        Round(
            application_id="app_001",
            round_number=1,
            type="aptitude",  # type: ignore[arg-type]
        )


def test_round_rejects_zero_max_score() -> None:
    with pytest.raises(ValidationError):
        Round(
            application_id="app_001",
            round_number=1,
            type="mcq",
            max_score=0.0,
        )


# ---------------------------------------------------------------------------
# Asset
# ---------------------------------------------------------------------------


def test_asset_accepts_valid_payload() -> None:
    asset = Asset(
        type="laptop",
        serial_number="LPT-2025-001",
        brand="Apple",
        model="MacBook Pro 14 M4",
        purchase_date=date(2025, 11, 1),
        status="available",
    )
    assert asset.type == "laptop"
    assert asset.assigned_to_candidate_id is None


def test_asset_rejects_unknown_type() -> None:
    with pytest.raises(ValidationError):
        Asset(
            type="tablet",  # type: ignore[arg-type]
            serial_number="x",
            brand="x",
            model="x",
            purchase_date=date(2025, 1, 1),
        )


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------


def test_document_accepts_valid_payload() -> None:
    doc = Document(
        candidate_id="cand_001",
        type="aadhar",
        file_url="https://storage.googleapis.com/aanya/aadhar.pdf",
        file_name="aadhar.pdf",
        mime_type="application/pdf",
        size_bytes=204800,
    )
    assert doc.verified is False
    assert doc.verification_score == 0.0


def test_document_rejects_score_above_one() -> None:
    with pytest.raises(ValidationError):
        Document(
            candidate_id="cand_001",
            type="pan",
            file_url="https://storage.googleapis.com/aanya/pan.pdf",
            file_name="pan.pdf",
            mime_type="application/pdf",
            size_bytes=1024,
            verification_score=1.5,
        )


def test_document_rejects_negative_size() -> None:
    with pytest.raises(ValidationError):
        Document(
            candidate_id="cand_001",
            type="pan",
            file_url="https://storage.googleapis.com/aanya/pan.pdf",
            file_name="pan.pdf",
            mime_type="application/pdf",
            size_bytes=-1,
        )


# ---------------------------------------------------------------------------
# Offer
# ---------------------------------------------------------------------------


def test_offer_accepts_valid_payload() -> None:
    offer = Offer(
        application_id="app_001",
        base_salary_lpa=18.0,
        joining_bonus_lpa=1.0,
        equity_units=100,
        joining_date=date(2026, 6, 1),
        expiry_date=date(2026, 6, 15),
        status="sent",
    )
    assert offer.status == "sent"


def test_offer_rejects_expiry_before_joining() -> None:
    with pytest.raises(ValidationError):
        Offer(
            application_id="app_001",
            base_salary_lpa=18.0,
            joining_date=date(2026, 6, 15),
            expiry_date=date(2026, 6, 1),
        )


def test_offer_rejects_negative_salary() -> None:
    with pytest.raises(ValidationError):
        Offer(
            application_id="app_001",
            base_salary_lpa=-1.0,
            joining_date=date(2026, 6, 1),
            expiry_date=date(2026, 6, 15),
        )


# ---------------------------------------------------------------------------
# CheatFlag
# ---------------------------------------------------------------------------


def test_cheat_flag_accepts_valid_payload() -> None:
    flag = CheatFlag(
        round_id="round_001",
        candidate_id="cand_001",
        type="tab_switch",
        severity="high",
        timestamp=_ts(),
        raw_data={"count": 4, "window": "10s"},
    )
    assert flag.severity == "high"


def test_cheat_flag_rejects_invalid_severity() -> None:
    with pytest.raises(ValidationError):
        CheatFlag(
            round_id="r",
            candidate_id="c",
            type="tab_switch",
            severity="critical",  # type: ignore[arg-type]
            timestamp=_ts(),
        )


def test_cheat_flag_rejects_unknown_type() -> None:
    with pytest.raises(ValidationError):
        CheatFlag(
            round_id="r",
            candidate_id="c",
            type="ear_visible",  # type: ignore[arg-type]
            severity="low",
            timestamp=_ts(),
        )


# ---------------------------------------------------------------------------
# AuditEvent
# ---------------------------------------------------------------------------


def test_audit_event_accepts_valid_payload() -> None:
    evt = AuditEvent(
        actor="resume_scorer",
        action="scored",
        entity_type="applications",
        entity_id="app_001",
        payload={"score": 82.5},
        timestamp=_ts(),
    )
    assert evt.actor == "resume_scorer"
    assert evt.payload["score"] == 82.5


def test_audit_event_rejects_unknown_actor() -> None:
    with pytest.raises(ValidationError):
        AuditEvent(
            actor="rogue_bot",  # type: ignore[arg-type]
            action="x",
            entity_type="jobs",
            entity_id="job_001",
        )


# ---------------------------------------------------------------------------
# Cross-cutting: extra fields are forbidden
# ---------------------------------------------------------------------------


def test_extra_fields_are_forbidden() -> None:
    """``extra='forbid'`` on the base catches typos before they ship."""

    with pytest.raises(ValidationError):
        Candidate(
            name="x",
            email="x@example.com",
            source="linkedin",
            unexpected_field="boom",  # type: ignore[call-arg]
        )
