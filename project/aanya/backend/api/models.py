"""Pydantic v2 request and response models for the HireJays HTTP layer.

The Firestore schemas in ``backend.db.schema`` are designed for storage
durability — they carry every field every agent needs and they enforce
strict UTC datetimes and other internal invariants. The HTTP surface
deliberately uses thinner models so the frontend has a smaller, more
forgiving contract to integrate against.

Conventions:
    * Every request model ends with ``Request``; every response model
      ends with ``Response``.
    * Optional fields default to ``None`` rather than to ``...`` so the
      frontend can omit them safely.
    * No business logic lives here — these are pure data definitions.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.db.schema import (
    ApplicationStatus,
    AssetStatus,
    AssetType,
    CandidateStatus,
    JobStatus,
    RoundType,
)


# ---------------------------------------------------------------------------
# Common
# ---------------------------------------------------------------------------


class _Base(BaseModel):
    """Base API model — strict by default, JSON-friendly on the wire."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------


class JobIntakeRequest(_Base):
    """Payload posted by the recruiter when opening a new role.

    Mirrors the recruiter intake form on the Next.js frontend and is
    fed straight into the JD Refiner agent.
    """

    title: str = Field(min_length=1, max_length=200)
    role: str = Field(default="", description="Free-form role summary.")
    experience_years_min: int = Field(ge=0, le=60)
    experience_years_max: int = Field(ge=0, le=60)
    location: str = Field(min_length=1, max_length=120)
    employment_type: Literal["full_time", "contract", "internship"] = "full_time"
    salary_min_lpa: float = Field(ge=0)
    salary_max_lpa: float = Field(ge=0)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    description: str = Field(default="")
    recruiter_id: str = Field(default="recruiter-default")
    hiring_manager_id: str = Field(default="hm-default")
    openings_count: int = Field(default=1, ge=1, le=1000)
    auto_source: bool = Field(
        default=False,
        description="If true the API kicks off the Sourcer in the background.",
    )


class JobIntakeResponse(_Base):
    """Result of the job-intake pipeline."""

    job_id: str
    refined_jd_id: str
    status: JobStatus
    auto_source_scheduled: bool


class JobSummaryResponse(_Base):
    """Lightweight job entry returned by ``GET /api/jobs``."""

    id: str
    title: str
    status: JobStatus
    location: str
    salary_min_lpa: float
    salary_max_lpa: float
    openings_count: int
    refined_jd_id: str
    created_at: datetime
    updated_at: datetime


class JobDetailResponse(_Base):
    """Full job detail including the refined JD and candidate stats."""

    job: JobSummaryResponse
    refined_jd: dict[str, Any] | None
    candidate_count: int


class JobStatusUpdateRequest(_Base):
    """Body for ``PUT /api/jobs/{id}/status``."""

    status: JobStatus


# ---------------------------------------------------------------------------
# Candidates
# ---------------------------------------------------------------------------


class CandidateSummaryResponse(_Base):
    """Lightweight candidate row for list views."""

    id: str
    name: str
    email: str
    source: str
    status: CandidateStatus
    skills: list[str]
    experience_years: float
    resume_url: str | None
    created_at: datetime


class CandidateDetailResponse(_Base):
    """Full candidate profile + most-recent resume score + applications."""

    candidate: CandidateSummaryResponse
    resume_score: dict[str, Any] | None
    applications: list[dict[str, Any]]


class ResumeUploadResponse(_Base):
    """Result of a multipart resume upload."""

    gs_uri: str
    https_url: str | None
    file_name: str
    size_bytes: int


class ScoreResumeResponse(_Base):
    """Result of triggering the Resume Scorer for a candidate."""

    candidate_id: str
    refined_jd_id: str
    score: dict[str, Any]


# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------


class ApplicationCreateRequest(_Base):
    """Body for ``POST /api/applications`` — link a candidate to a job."""

    job_id: str
    candidate_id: str


class ApplicationSummaryResponse(_Base):
    """Lightweight application row for list views."""

    id: str
    job_id: str
    candidate_id: str
    status: ApplicationStatus
    current_round: int
    resume_score: float
    created_at: datetime


class ApplicationDetailResponse(_Base):
    """Full application detail + every round + audit trail."""

    application: ApplicationSummaryResponse
    rounds: list[dict[str, Any]]


class ApplicationAdvanceResponse(_Base):
    """Result of advancing an application to the next round."""

    application_id: str
    new_status: ApplicationStatus
    new_round: int


# ---------------------------------------------------------------------------
# Rounds
# ---------------------------------------------------------------------------


class GenerateMCQRequest(_Base):
    """Body for ``POST /api/rounds/{application_id}/generate-mcq``."""

    num_questions: int = Field(default=30, ge=5, le=120)
    time_limit_minutes: int = Field(default=30, ge=5, le=240)


class GenerateMCQResponse(_Base):
    """Result of generating an MCQ test for an application."""

    round_id: str
    test_id: str
    num_questions: int
    time_limit_minutes: int


class MCQAnswerSubmission(_Base):
    """Body for ``POST /api/rounds/{round_id}/submit-mcq``."""

    candidate_id: str
    answers: dict[str, int] = Field(default_factory=dict)
    started_at: datetime
    submitted_at: datetime
    time_spent_seconds: int = Field(ge=0)


class GenerateCodingRequest(_Base):
    """Body for ``POST /api/rounds/{application_id}/generate-coding``."""

    num_problems: int = Field(default=2, ge=1, le=5)


class GenerateCodingResponse(_Base):
    """Result of generating a coding test."""

    round_id: str
    test_id: str
    num_problems: int


class CodingSubmissionEntry(_Base):
    """One coding-problem submission inside a round submission payload."""

    problem_id: str
    language: Literal["python", "javascript", "java", "cpp"]
    code: str


class CodingRoundSubmission(_Base):
    """Body for ``POST /api/rounds/{round_id}/submit-coding``."""

    candidate_id: str
    submissions: list[CodingSubmissionEntry]
    submitted_at: datetime


class CheatEventEntry(_Base):
    """One cheating signal in a batch posted from the browser."""

    type: str
    timestamp: datetime
    candidate_id: str
    details: dict[str, Any] = Field(default_factory=dict)


class CheatEventsBatch(_Base):
    """Body for ``POST /api/rounds/{round_id}/cheat-events``."""

    events: list[CheatEventEntry]
    aggregate: bool = Field(
        default=False,
        description="Run cheat_detector.aggregate_cheat_flags after persisting.",
    )


class CheatFrameRequest(_Base):
    """Body for ``POST /api/rounds/{round_id}/cheat-frame``."""

    frame_b64: str = Field(min_length=1, description="Base64-encoded JPEG.")
    candidate_id: str


class SchedulingRequest(_Base):
    """Body for ``POST /api/rounds/{application_id}/schedule-interview``."""

    round_type: Literal["tech1", "tech2", "hr"]
    candidate_id: str
    candidate_email: EmailStr
    interviewer_email: EmailStr | None = None
    preferred_at: datetime | None = None
    duration_minutes: int = Field(default=45, ge=15, le=240)


class SchedulingResponse(_Base):
    """Result of booking an interview slot."""

    round_id: str
    scheduled_at: datetime
    meeting_url: str
    calendar_event_id: str
    interviewer_email: str


class TestForCandidateResponse(_Base):
    """Sanitised test payload returned to the candidate browser.

    Strips ``correct_answer_index`` and ``explanation`` from every
    question so the candidate cannot reverse-engineer the answers.
    """

    round_id: str
    type: RoundType
    test: dict[str, Any]


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------


class AssetSummaryResponse(_Base):
    """Lightweight asset row for list views."""

    id: str
    type: AssetType
    serial_number: str
    brand: str
    model: str
    status: AssetStatus
    assigned_to_candidate_id: str | None


class AssetSummaryGroup(_Base):
    """Per-type asset counts for the dashboard summary cards."""

    type: AssetType
    total: int
    available: int
    assigned: int
    in_repair: int
    retired: int


class AssetSummaryReport(_Base):
    """Top-level dashboard counts response."""

    by_type: list[AssetSummaryGroup]
    total: int


class AssetAssignRequest(_Base):
    """Body for ``POST /api/assets/assign``."""

    asset_ids: list[str] = Field(min_length=1)
    candidate_id: str


class AssetAssignResponse(_Base):
    """Result of an atomic asset-assignment call."""

    candidate_id: str
    assets: list[AssetSummaryResponse]


__all__: list[str] = [
    # Jobs
    "JobIntakeRequest",
    "JobIntakeResponse",
    "JobSummaryResponse",
    "JobDetailResponse",
    "JobStatusUpdateRequest",
    # Candidates
    "CandidateSummaryResponse",
    "CandidateDetailResponse",
    "ResumeUploadResponse",
    "ScoreResumeResponse",
    # Applications
    "ApplicationCreateRequest",
    "ApplicationSummaryResponse",
    "ApplicationDetailResponse",
    "ApplicationAdvanceResponse",
    # Rounds
    "GenerateMCQRequest",
    "GenerateMCQResponse",
    "MCQAnswerSubmission",
    "GenerateCodingRequest",
    "GenerateCodingResponse",
    "CodingSubmissionEntry",
    "CodingRoundSubmission",
    "CheatEventEntry",
    "CheatEventsBatch",
    "CheatFrameRequest",
    "SchedulingRequest",
    "SchedulingResponse",
    "TestForCandidateResponse",
    # Assets
    "AssetSummaryResponse",
    "AssetSummaryGroup",
    "AssetSummaryReport",
    "AssetAssignRequest",
    "AssetAssignResponse",
]
