"""Pydantic v2 schemas for every Firestore collection used by HireJays.

Every model is the canonical wire format passed between the 15 HireJays
agents. Field names and value formats here are a stable contract — agents
read and write these documents through the repository layer in
``backend.db.repositories`` and must never bypass them.

Conventions:
    * Every document carries ``id``, ``created_at``, ``updated_at``.
    * All datetimes are timezone-aware (UTC). The ``UtcDatetime`` alias
      defined below enforces this at validation time.
    * String enums are expressed as ``typing.Literal`` so Firestore stays
      schema-less while Pydantic gives us strict validation in Python.
    * Money values are denominated in INR Lakhs Per Annum (LPA) — HireJays
      is an India-first product.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

# ---------------------------------------------------------------------------
# Shared aliases & enum literals
# ---------------------------------------------------------------------------

UtcDatetime = Annotated[datetime, Field(description="UTC timezone-aware datetime.")]
"""Datetime alias — values must carry ``tzinfo`` (UTC enforced by validator)."""

# Status / kind literals are reused across the file. They are declared
# at module scope so other modules can import them without depending on
# a particular schema class.

JobStatus = Literal["draft", "open", "paused", "filled", "closed"]
"""Lifecycle states for a Job posting."""

CandidateSource = Literal["linkedin", "naukri", "email", "github", "direct"]
"""Channels the Multi-Source Sourcer can pull a Candidate from."""

CandidateStatus = Literal[
    "new",
    "screening",
    "testing",
    "interviewing",
    "offered",
    "hired",
    "rejected",
    "withdrawn",
]
"""High-level Candidate lifecycle (independent of any single Application)."""

ApplicationStatus = Literal[
    "new",
    "mcq_pending",
    "mcq_passed",
    "mcq_failed",
    "coding_pending",
    "coding_passed",
    "coding_failed",
    "tech1_scheduled",
    "tech1_passed",
    "tech1_failed",
    "tech2_scheduled",
    "tech2_passed",
    "tech2_failed",
    "hr_scheduled",
    "hr_passed",
    "hr_failed",
    "offered",
    "accepted",
    "rejected",
    "withdrawn",
]
"""Per-round Application state, written by each gating agent."""

RoundType = Literal["mcq", "coding", "tech1", "tech2", "hr"]
"""The five interview round flavours HireJays runs."""

RoundStatus = Literal["scheduled", "in_progress", "completed", "cancelled"]
"""Lifecycle of a single Round document."""

RoundDecision = Literal["shortlisted", "rejected", "pending"]
"""Decision rendered by the round-owning agent."""

AssetType = Literal["laptop", "mouse", "keyboard", "monitor", "headset", "webcam", "phone"]
"""Inventory categories the Asset Assigner manages."""

AssetStatus = Literal["available", "assigned", "in_repair", "retired"]
"""Live state of a physical Asset."""

DocumentType = Literal[
    "aadhar",
    "pan",
    "bank_passbook",
    "cancelled_cheque",
    "photo",
    "education_cert",
    "experience_letter",
    "relieving_letter",
    "offer_letter_signed",
]
"""Document categories the Day-1 verifier accepts."""

OfferStatus = Literal["draft", "sent", "viewed", "accepted", "rejected", "expired", "revoked"]
"""Lifecycle of an Offer letter."""

CheatFlagType = Literal[
    "tab_switch",
    "copy_paste",
    "face_not_visible",
    "multiple_faces",
    "unusual_typing",
    "fullscreen_exit",
    "external_screen_detected",
]
"""Categories of suspicious behaviour the Cheat Detector emits."""

CheatFlagSeverity = Literal["low", "medium", "high"]
"""Severity bucket assigned to a CheatFlag."""

AuditActor = Literal[
    "coordinator",
    "jd_refiner",
    "sourcer",
    "resume_scorer",
    "mcq_test",
    "cheat_detector",
    "coding_test",
    "auto_notifier",
    "scheduler",
    "tech_interviewer_1",
    "tech_interviewer_2",
    "hr_negotiator",
    "offer_generator",
    "asset_assigner",
    "doc_verifier_day1",
    "human",
]
"""Every entity (15 agents + ``human``) that can write to the audit log."""


def _utc_now() -> datetime:
    """Return ``datetime.now`` pinned to UTC.

    Centralised so tests can monkey-patch a single symbol when they need
    deterministic timestamps.

    Returns:
        Timezone-aware UTC datetime.
    """

    return datetime.now(tz=timezone.utc)


# ---------------------------------------------------------------------------
# Base document
# ---------------------------------------------------------------------------


class FirestoreDocument(BaseModel):
    """Common fields every Firestore document carries.

    Subclasses inherit ``id``, ``created_at`` and ``updated_at`` plus the
    shared ``model_config`` so we configure Pydantic in exactly one place.
    """

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        populate_by_name=True,
        ser_json_timedelta="iso8601",
    )

    id: str = Field(default="", description="Firestore document id; empty until persisted.")
    created_at: UtcDatetime = Field(default_factory=_utc_now)
    updated_at: UtcDatetime = Field(default_factory=_utc_now)

    @field_validator("created_at", "updated_at", mode="after")
    @classmethod
    def _require_utc(cls, value: datetime) -> datetime:
        """Reject naive datetimes and enforce UTC.

        Args:
            value: Datetime supplied by the caller.

        Returns:
            The same value, normalised to UTC.

        Raises:
            ValueError: If ``value`` is naive (``tzinfo`` is ``None``).
        """

        if value.tzinfo is None:
            raise ValueError("datetime must be timezone-aware (UTC).")
        return value.astimezone(timezone.utc)

    @field_validator("created_at", "updated_at", mode="after")
    @classmethod
    def _reject_future(cls, value: datetime) -> datetime:
        """Reject timestamps more than 60s in the future.

        Allow a small skew to absorb clock drift across Cloud Run
        instances but flag clearly bogus timestamps.

        Args:
            value: Datetime to inspect.

        Returns:
            The unchanged value when within tolerance.

        Raises:
            ValueError: If ``value`` is more than 60 seconds ahead of now.
        """

        now = _utc_now()
        if (value - now).total_seconds() > 60:
            raise ValueError("timestamp is in the future.")
        return value


# ---------------------------------------------------------------------------
# RefinedJD
# ---------------------------------------------------------------------------


class RefinedJD(FirestoreDocument):
    """Structured job description produced by the JD Refiner agent.

    Mirrors ``agents.jd_refiner.agent.RefinedJD`` so the agent output can
    be persisted directly. Downstream sourcer / scorer / MCQ agents read
    these documents to drive their behaviour.
    """

    title: str = Field(description="Canonical job title, e.g. 'Senior Python Engineer'.")
    seniority: Literal["fresher", "junior", "mid", "senior", "lead", "principal"]
    experience_years_min: int = Field(ge=0, le=60)
    experience_years_max: int = Field(ge=0, le=60)
    location: str
    employment_type: Literal["full_time", "contract", "internship"]
    remote_policy: Literal["onsite", "hybrid", "remote"]
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    salary_range_lpa: tuple[float, float] = Field(
        description="(min, max) annual cost-to-company in INR Lakhs Per Annum.",
    )
    keywords_for_sourcing: list[str] = Field(default_factory=list)

    @field_validator("salary_range_lpa", mode="after")
    @classmethod
    def _check_salary_range(cls, value: tuple[float, float]) -> tuple[float, float]:
        """Ensure both endpoints are non-negative and ordered.

        Args:
            value: ``(min, max)`` salary tuple.

        Returns:
            The validated tuple.

        Raises:
            ValueError: If either endpoint is negative or ``max < min``.
        """

        low, high = value
        if low < 0 or high < 0:
            raise ValueError("salary endpoints must be non-negative.")
        if high < low:
            raise ValueError("salary_range_lpa max must be >= min.")
        return value


# ---------------------------------------------------------------------------
# Job
# ---------------------------------------------------------------------------


class Job(FirestoreDocument):
    """A live job opening backed by a ``RefinedJD``."""

    title: str = Field(description="Display title — usually mirrors RefinedJD.title.")
    refined_jd_id: str = Field(description="FK to ``refined_jds/{id}``.")
    recruiter_id: str
    hiring_manager_id: str
    status: JobStatus = "draft"
    salary_min_lpa: float = Field(ge=0)
    salary_max_lpa: float = Field(ge=0)
    location: str
    openings_count: int = Field(ge=1, le=1000)

    @field_validator("salary_max_lpa")
    @classmethod
    def _max_ge_min(cls, value: float, info: Any) -> float:
        """Validate ``salary_max_lpa >= salary_min_lpa``.

        Args:
            value: Proposed maximum salary.
            info: Pydantic ``ValidationInfo`` with sibling fields.

        Returns:
            The validated value.

        Raises:
            ValueError: If ``value`` is below ``salary_min_lpa``.
        """

        low = info.data.get("salary_min_lpa")
        if low is not None and value < low:
            raise ValueError("salary_max_lpa must be >= salary_min_lpa.")
        return value


# ---------------------------------------------------------------------------
# Candidate
# ---------------------------------------------------------------------------


class Candidate(FirestoreDocument):
    """A person HireJays is considering — independent of any specific Job."""

    name: str
    email: str = Field(description="Primary contact email; uniqueness enforced at the repo layer.")
    phone: str | None = None
    source: CandidateSource
    source_url: HttpUrl | None = None
    resume_url: HttpUrl | None = Field(
        default=None,
        description="Cloud Storage signed URL of the parsed resume.",
    )
    github_url: HttpUrl | None = None
    linkedin_url: HttpUrl | None = None
    headline: str | None = Field(default=None, description="LinkedIn-style headline / tagline.")
    location: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience_years: float = Field(default=0.0, ge=0.0, le=60.0)
    status: CandidateStatus = "new"
    raw_source_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Untransformed payload from the source (LinkedIn, GitHub, etc.).",
    )


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------


class AuditTrailEvent(BaseModel):
    """Compact denormalised audit entry embedded inside an Application.

    The full AuditEvent collection remains the source of truth; this
    embedded list is a fast-read cache so the dashboard does not have to
    join across collections to render a single candidate's timeline.
    """

    model_config = ConfigDict(extra="forbid")

    actor: AuditActor
    action: str
    timestamp: UtcDatetime
    note: str | None = None


class Application(FirestoreDocument):
    """A single Candidate competing for a single Job."""

    job_id: str
    candidate_id: str
    status: ApplicationStatus = "new"
    current_round: int = Field(default=0, ge=0, le=5)
    resume_score: float = Field(default=0.0, ge=0.0, le=100.0)
    scores: dict[str, float] = Field(
        default_factory=dict,
        description="Map of round_id -> score (0-100). Mirrors Round.score.",
    )
    audit_trail: list[AuditTrailEvent] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Round
# ---------------------------------------------------------------------------


class Round(FirestoreDocument):
    """One leg of an Application's funnel (MCQ, coding, tech1/2, HR)."""

    application_id: str
    round_number: int = Field(ge=1, le=5)
    type: RoundType
    status: RoundStatus = "scheduled"
    score: float = Field(default=0.0, ge=0.0, le=100.0)
    max_score: float = Field(default=100.0, gt=0.0)
    passed: bool = False
    raw_responses: dict[str, Any] = Field(
        default_factory=dict,
        description="Verbatim candidate answers / code / transcript.",
    )
    decision: RoundDecision = "pending"
    decision_reason: str = ""
    scheduled_at: UtcDatetime | None = None
    started_at: UtcDatetime | None = None
    completed_at: UtcDatetime | None = None


# ---------------------------------------------------------------------------
# Asset
# ---------------------------------------------------------------------------


class Asset(FirestoreDocument):
    """A physical inventory item the Asset Assigner can hand out on Day 1."""

    type: AssetType
    serial_number: str
    brand: str
    model: str
    purchase_date: date
    status: AssetStatus = "available"
    assigned_to_candidate_id: str | None = None
    assigned_at: UtcDatetime | None = None
    notes: str = ""


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------


class Document(FirestoreDocument):
    """A KYC / onboarding document uploaded by a Candidate."""

    candidate_id: str
    type: DocumentType
    file_url: HttpUrl
    file_name: str
    mime_type: str
    size_bytes: int = Field(ge=0)
    verified: bool = False
    verification_score: float = Field(default=0.0, ge=0.0, le=1.0)
    verification_notes: str = ""
    uploaded_at: UtcDatetime = Field(default_factory=_utc_now)
    verified_at: UtcDatetime | None = None


# ---------------------------------------------------------------------------
# Offer
# ---------------------------------------------------------------------------


class Offer(FirestoreDocument):
    """Generated offer letter for an Application."""

    application_id: str
    base_salary_lpa: float = Field(ge=0)
    joining_bonus_lpa: float = Field(default=0.0, ge=0)
    equity_units: int = Field(default=0, ge=0)
    joining_date: date
    expiry_date: date
    status: OfferStatus = "draft"
    pdf_url: HttpUrl | None = None
    esign_url: HttpUrl | None = None
    sent_at: UtcDatetime | None = None
    accepted_at: UtcDatetime | None = None

    @field_validator("expiry_date")
    @classmethod
    def _expiry_after_joining(cls, value: date, info: Any) -> date:
        """Validate ``expiry_date >= joining_date``.

        Args:
            value: Proposed expiry date.
            info: Pydantic ``ValidationInfo`` for sibling access.

        Returns:
            The validated date.

        Raises:
            ValueError: If ``value`` precedes ``joining_date``.
        """

        joining = info.data.get("joining_date")
        if joining is not None and value < joining:
            raise ValueError("expiry_date cannot precede joining_date.")
        return value


# ---------------------------------------------------------------------------
# CheatFlag
# ---------------------------------------------------------------------------


GeneratedTestType = Literal["mcq", "coding"]
"""Test categories cached in the per-job ``generated_tests`` collection."""


class GeneratedTest(FirestoreDocument):
    """A pre-generated MCQ or coding test cached at the Job level.

    Recruiters trigger generation once (typically on "Source candidates")
    and every candidate that subsequently applies for the role takes the
    same paper. Documents are keyed by ``(job_id, type)`` at the repo
    layer so a job has at most one MCQ and one coding test in this
    collection.

    Attributes:
        job_id: FK to ``jobs/{id}``.
        type: ``"mcq"`` or ``"coding"``.
        test_id: Caller-assigned id of the underlying ``MCQTest`` /
            ``CodingTest`` payload.
        payload: Full ``MCQTest`` / ``CodingTest`` dict (validated by the
            agent's own pydantic schema before persisting).
        used_stub: True when the cached test came from the deterministic
            stub fixtures (LLM unavailable).
        generated_at: When the LLM (or stub) emitted this test.
    """

    job_id: str
    type: GeneratedTestType
    test_id: str
    payload: dict[str, Any] = Field(default_factory=dict)
    used_stub: bool = False
    generated_at: UtcDatetime = Field(default_factory=_utc_now)


class CheatFlag(FirestoreDocument):
    """A single suspicious-behaviour signal raised by the Cheat Detector."""

    round_id: str
    candidate_id: str
    type: CheatFlagType
    severity: CheatFlagSeverity
    timestamp: UtcDatetime
    evidence_url: HttpUrl | None = Field(
        default=None,
        description="Cloud Storage URL of the screenshot / clip / log line.",
    )
    raw_data: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# AuditEvent
# ---------------------------------------------------------------------------


class AuditEvent(FirestoreDocument):
    """Append-only event written by every agent or human action."""

    actor: AuditActor
    action: str = Field(description="Short verb, e.g. 'created', 'scored', 'rejected'.")
    entity_type: str = Field(description="Collection name of the affected document.")
    entity_id: str
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: UtcDatetime = Field(default_factory=_utc_now)


# ---------------------------------------------------------------------------
# Public re-exports
# ---------------------------------------------------------------------------


__all__: list[str] = [
    # Base / aliases
    "FirestoreDocument",
    "UtcDatetime",
    # Documents
    "RefinedJD",
    "Job",
    "Candidate",
    "Application",
    "AuditTrailEvent",
    "Round",
    "Asset",
    "Document",
    "Offer",
    "CheatFlag",
    "AuditEvent",
    "GeneratedTest",
    "GeneratedTestType",
    # Literals
    "JobStatus",
    "CandidateSource",
    "CandidateStatus",
    "ApplicationStatus",
    "RoundType",
    "RoundStatus",
    "RoundDecision",
    "AssetType",
    "AssetStatus",
    "DocumentType",
    "OfferStatus",
    "CheatFlagType",
    "CheatFlagSeverity",
    "AuditActor",
]
