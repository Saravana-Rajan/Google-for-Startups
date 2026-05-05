"""Pydantic schemas for the Tech Interviewer 1 (Arjun) agent.

These models define the contract between three sub-agents (question
generator, runtime interviewer, scorer) and the rest of the HireJays
pipeline. They are intentionally narrow, persona-agnostic on the data
side, and reusable by future avatar-driven interviewers (Vikram for
Round 4, Ananya for Round 5).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class InterviewQuestion(BaseModel):
    """A single technical question Arjun will ask the candidate.

    The ``expected_keywords`` and ``follow_up_hints`` are graders'
    notes — they are NEVER spoken to the candidate, they merely tell
    the live agent (and the post-hoc scorer) what a good answer looks
    like and which thread to pull when the answer is shallow.
    """

    id: str = Field(description="Stable per-set question id, e.g. 'q1'.")
    text: str = Field(description="The question Arjun will read aloud.")
    category: Literal[
        "fundamentals",
        "data_structures",
        "debugging",
        "code_reading",
        "language_specific",
    ] = Field(description="Bucket the question falls into.")
    difficulty: Literal["easy", "medium", "hard"] = Field(
        description="Cognitive difficulty for the target seniority.",
    )
    skill_tested: str = Field(
        description="The single primary JD skill this question probes.",
    )
    expected_keywords: list[str] = Field(
        default_factory=list,
        description="Signals of a good answer (terms / concepts to listen for).",
    )
    follow_up_hints: list[str] = Field(
        default_factory=list,
        description="Probes Arjun may ask if the first answer is shallow.",
    )


class InterviewQuestionSet(BaseModel):
    """The 5-8 questions tailored to one candidate-job pairing."""

    id: str = Field(description="Stable id for this question set.")
    job_id: str = Field(description="FK to the parent job.")
    candidate_id: str = Field(description="FK to the candidate being interviewed.")
    questions: list[InterviewQuestion] = Field(
        description="Ordered list of questions Arjun will ask.",
        min_length=5,
        max_length=8,
    )
    persona_name: Literal["Arjun"] = Field(default="Arjun")
    avatar_id: str = Field(description="HeyGen Streaming Avatar id used to render Arjun.")
    voice_id: str = Field(description="HeyGen voice id used for Arjun's speech.")
    generated_at: datetime = Field(description="Generation timestamp (UTC).")


class CandidateResponse(BaseModel):
    """One question -> one candidate answer (plus webcam/voice signals)."""

    question_id: str = Field(description="FK to InterviewQuestion.id.")
    transcript: str = Field(description="ASR transcript of what the candidate said.")
    response_seconds: float = Field(
        ge=0.0,
        description="Wall-clock seconds the candidate spent answering.",
    )
    confidence_signals: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Webcam-derived behavioural signals, e.g. "
            "{'face_visible': bool, 'eye_contact_pct': float, "
            "'hesitation_count': int}."
        ),
    )
    follow_up_asked: bool = Field(
        default=False,
        description="True if Arjun asked the planned follow-up after the answer.",
    )


class InterviewSession(BaseModel):
    """One end-to-end Arjun interview, captured for replay and scoring."""

    id: str = Field(description="Stable session id.")
    job_id: str
    candidate_id: str
    question_set_id: str = Field(description="FK to InterviewQuestionSet.id.")
    started_at: datetime
    ended_at: datetime | None = Field(
        default=None,
        description="Filled in when the session is closed cleanly.",
    )
    responses: list[CandidateResponse] = Field(default_factory=list)
    heygen_session_id: str | None = Field(
        default=None,
        description="HeyGen Streaming Avatar session id (or stub-arjun-XXXX).",
    )
    full_transcript: str | None = Field(
        default=None,
        description="Complete back-and-forth conversation joined into one string.",
    )


class InterviewResult(BaseModel):
    """Structured grade Arjun emits after the session ends.

    Persisted to ``Round.raw_responses`` (with ``Round.type='tech1'``) and
    summarised onto the candidate's ``Application.scores['tech1']``.
    """

    session_id: str = Field(description="FK to InterviewSession.id.")
    overall_score: float = Field(
        ge=0,
        le=100,
        description="Weighted overall score (0-100).",
    )
    technical_score: float = Field(
        ge=0,
        le=100,
        description="How well the candidate handled the technical content.",
    )
    communication_score: float = Field(
        ge=0,
        le=100,
        description="Clarity, structure, and articulation of answers.",
    )
    confidence_score: float = Field(
        ge=0,
        le=100,
        description="Behavioural confidence (eye contact, hesitation, voice).",
    )
    per_question_breakdown: list[dict[str, Any]] = Field(
        default_factory=list,
        description=(
            "One entry per question with shape "
            "{'question_id', 'candidate_answer_summary', 'score', 'reasoning'}."
        ),
    )
    strengths: list[str] = Field(
        default_factory=list,
        description="3-5 concrete strengths observed.",
    )
    concerns: list[str] = Field(
        default_factory=list,
        description="0-5 concerns / gaps observed.",
    )
    decision: Literal["shortlist", "maybe", "reject"] = Field(
        description="Round-3 verdict feeding the funnel state machine.",
    )
    decision_reason: str = Field(description="One-paragraph justification for the verdict.")
    recommended_focus_for_next_round: list[str] = Field(
        default_factory=list,
        description="Hints handed off to Vikram (Round 4) for system-design depth.",
    )
