"""Pydantic v2 schemas for the HR + Salary Negotiator (Ananya) agent.

Round 5 of HireJays' five-round funnel. This package owns the
``type="hr"`` Round, in which Ananya conducts a behavioural interview
and then negotiates salary live with the candidate over a HeyGen
streaming avatar.

The schema split mirrors the four sub-agents that operate on the round:

* :class:`BehavioralQuestion` / :class:`BehavioralQuestionSet` -- emitted
  by ``behavioral_generator_agent`` from the refined JD.
* :class:`BehavioralResponse` -- captured live during the interview run
  by ``interviewer_runtime_agent``.
* :class:`SalaryNegotiation` -- one round of back-and-forth produced by
  ``negotiator_agent``; the helper :func:`negotiate_salary` returns a
  list of these.
* :class:`HRSession` -- the full session bundle persisted into Firestore.
* :class:`HRResult` -- the final grade emitted by ``scorer_agent``.

All schemas are pure-data Pydantic v2 models so they can be safely
round-tripped through Firestore, the LLM ``output_schema`` mechanism,
and the FastAPI surface.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Behavioural interview
# ---------------------------------------------------------------------------


BehavioralCategory = Literal[
    "leadership",
    "conflict",
    "initiative",
    "collaboration",
    "growth_mindset",
    "ethics",
]
"""Behavioural-interview question buckets Ananya rotates through."""


class BehavioralQuestion(BaseModel):
    """A single behavioural question Ananya will ask the candidate.

    The ``expected_themes`` field is a grader's note -- it is NEVER
    spoken to the candidate. It tells the post-hoc scorer which threads
    a strong answer should weave together (e.g. ``["empathy",
    "ownership", "concrete_outcome"]``).

    Attributes:
        id: Stable per-set question identifier (e.g. ``"q1"``).
        text: The question Ananya will read aloud.
        category: Bucket the question falls into; used to ensure
            coverage across the canonical six behavioural axes.
        expected_themes: Themes a high-quality answer should hit.
    """

    id: str = Field(description="Stable per-set question id, e.g. 'q1'.")
    text: str = Field(description="The question Ananya will read aloud.")
    category: BehavioralCategory = Field(
        description="The behavioural axis this question probes.",
    )
    expected_themes: list[str] = Field(
        default_factory=list,
        description="Themes a strong answer should weave together.",
    )


class BehavioralQuestionSet(BaseModel):
    """The 4-6 questions tailored to one candidate-job pairing.

    The persona, avatar, and voice fields pin Ananya's identity so the
    runtime agent renders a consistent character across sessions.

    Attributes:
        id: Stable identifier for this question set.
        job_id: FK to the parent job.
        candidate_id: FK to the candidate being interviewed.
        questions: Ordered list (4-6 items) Ananya will ask.
        persona_name: Always ``"Ananya"`` for this agent.
        avatar_id: HeyGen Streaming Avatar id used to render Ananya.
        voice_id: HeyGen voice id used for Ananya's speech.
        generated_at: Generation timestamp (UTC).
    """

    id: str = Field(description="Stable id for this question set.")
    job_id: str = Field(description="FK to the parent job.")
    candidate_id: str = Field(description="FK to the candidate being interviewed.")
    questions: list[BehavioralQuestion] = Field(
        description="Ordered list of behavioural questions Ananya will ask.",
        min_length=4,
        max_length=6,
    )
    persona_name: Literal["Ananya"] = Field(default="Ananya")
    avatar_id: str = Field(description="HeyGen Streaming Avatar id used to render Ananya.")
    voice_id: str = Field(description="HeyGen voice id used for Ananya's speech.")
    generated_at: datetime = Field(description="Generation timestamp (UTC).")


class BehavioralResponse(BaseModel):
    """One question -> one candidate answer captured live.

    Attributes:
        question_id: FK to :attr:`BehavioralQuestion.id`.
        transcript: ASR transcript of what the candidate said.
        response_seconds: Wall-clock seconds spent answering.
        sentiment_signals: Free-form bag of behavioural signals
            (e.g. ``{"tone": "calm", "story_depth": "deep"}``); the
            scorer reads this opportunistically.
        follow_up_asked: True if Ananya asked her planned "tell me more"
            probe after the initial answer.
    """

    question_id: str = Field(description="FK to BehavioralQuestion.id.")
    transcript: str = Field(description="ASR transcript of what the candidate said.")
    response_seconds: float = Field(
        ge=0.0,
        description="Wall-clock seconds the candidate spent answering.",
    )
    sentiment_signals: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Voice + text-derived behavioural signals, e.g. "
            "{'tone': 'warm', 'story_depth': 'shallow', 'pauses': 3}."
        ),
    )
    follow_up_asked: bool = Field(
        default=False,
        description="True if Ananya asked the 'tell me more' follow-up.",
    )


# ---------------------------------------------------------------------------
# Salary negotiation
# ---------------------------------------------------------------------------


class SalaryNegotiation(BaseModel):
    """One round of back-and-forth in the salary negotiation.

    Each round captures the candidate's ask, Ananya's counter-offer,
    whether the round closed in agreement, and the human-readable reason
    Ananya gave. The full negotiation transcript is the ordered list of
    these rounds.

    Attributes:
        round_no: 1-indexed round number; the policy caps at 3 rounds.
        candidate_ask_lpa: The candidate's stated ask in INR LPA.
        ananya_offer_lpa: The counter-offer Ananya made (INR LPA).
        agreed: True if both sides converged on this round.
        reason_given: Short, warm justification Ananya delivered out
            loud (e.g. ``"that's outside our band, but we can
            offer..."``).
    """

    round_no: int = Field(ge=1, le=10, description="1-indexed negotiation round.")
    candidate_ask_lpa: float = Field(
        ge=0.0,
        description="Candidate's stated ask for this round (INR LPA).",
    )
    ananya_offer_lpa: float = Field(
        ge=0.0,
        description="Ananya's counter-offer for this round (INR LPA).",
    )
    agreed: bool = Field(
        default=False,
        description="True iff this round closed the negotiation in agreement.",
    )
    reason_given: str = Field(
        description="Short justification Ananya delivered to the candidate.",
    )


# ---------------------------------------------------------------------------
# Session + final result
# ---------------------------------------------------------------------------


HRDecision = Literal["offer", "maybe", "reject"]
"""Final decision bucket the HR round emits."""


class HRSession(BaseModel):
    """One end-to-end Ananya HR session, captured for replay and scoring.

    Attributes:
        id: Stable session identifier.
        job_id: FK to the parent job.
        candidate_id: FK to the candidate.
        question_set_id: FK to :attr:`BehavioralQuestionSet.id`.
        started_at: Session start timestamp (UTC).
        ended_at: Filled in when the session is closed cleanly.
        behavioral_responses: One entry per question asked.
        salary_negotiations: Ordered list of negotiation rounds.
        full_transcript: Complete back-and-forth (interview + salary).
        heygen_session_id: HeyGen Streaming Avatar session id (or
            ``"stub-ananya-XXXX"`` in stub mode).
    """

    id: str = Field(description="Stable session id.")
    job_id: str
    candidate_id: str
    question_set_id: str = Field(description="FK to BehavioralQuestionSet.id.")
    started_at: datetime
    ended_at: datetime | None = Field(
        default=None,
        description="Filled in when the session is closed cleanly.",
    )
    behavioral_responses: list[BehavioralResponse] = Field(default_factory=list)
    salary_negotiations: list[SalaryNegotiation] = Field(default_factory=list)
    full_transcript: str | None = Field(
        default=None,
        description="Complete back-and-forth conversation joined into one string.",
    )
    heygen_session_id: str | None = Field(
        default=None,
        description="HeyGen Streaming Avatar session id (or stub-ananya-XXXX).",
    )


class HRResult(BaseModel):
    """Structured grade Ananya emits after the HR session ends.

    Persisted to ``Round.raw_responses`` (with ``Round.type='hr'``) and
    summarised onto the candidate's ``Application.scores['hr']``.

    Attributes:
        session_id: FK to :attr:`HRSession.id`.
        behavioral_score: Quality of the candidate's behavioural answers
            (0-100). Weighted 50% in the overall HR grade.
        culture_fit_score: Cultural alignment with the JD's stated
            company hints (0-100). Weighted 30%.
        final_salary_lpa: The agreed compensation (INR LPA), or
            ``None`` when no agreement was reached.
        salary_agreed: True iff the negotiation closed with both sides
            converging.
        decision: ``"offer"`` / ``"maybe"`` / ``"reject"`` -- the
            funnel-state-machine verdict for Round 5.
        decision_reason: One-paragraph human-readable justification.
        role_concerns: 0-5 concrete concerns about the role fit
            (handed to the recruiter for follow-up).
    """

    session_id: str = Field(description="FK to HRSession.id.")
    behavioral_score: float = Field(
        ge=0.0,
        le=100.0,
        description="Quality of behavioural answers (0-100).",
    )
    culture_fit_score: float = Field(
        ge=0.0,
        le=100.0,
        description="Cultural alignment with the JD (0-100).",
    )
    final_salary_lpa: float | None = Field(
        default=None,
        description="Agreed compensation (INR LPA), or None if no deal.",
    )
    salary_agreed: bool = Field(
        default=False,
        description="True iff the salary negotiation closed in agreement.",
    )
    decision: HRDecision = Field(
        description="Round-5 verdict: offer / maybe / reject.",
    )
    decision_reason: str = Field(
        description="One-paragraph justification for the verdict.",
    )
    role_concerns: list[str] = Field(
        default_factory=list,
        description="0-5 concrete role-fit concerns surfaced during the round.",
    )


__all__: list[str] = [
    # Literals
    "BehavioralCategory",
    "HRDecision",
    # Schemas
    "BehavioralQuestion",
    "BehavioralQuestionSet",
    "BehavioralResponse",
    "SalaryNegotiation",
    "HRSession",
    "HRResult",
]
