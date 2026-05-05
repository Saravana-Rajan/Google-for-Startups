"""Pydantic schemas for the Tech Interviewer 2 (Vikram) agent.

This is HireJays' second technical interview round (Round 4): a system
design / architecture deep-dive run by the AI persona "Vikram". The shapes
defined here are the contract between the question generator, the runtime
interviewer (HeyGen avatar), and the scorer.

The schema mirrors :mod:`agents.tech_interviewer_1.schemas` (Round 3, the
coding/DSA interview run by "Arjun") so the orchestrator can swap rounds
without re-coding plumbing. Two deltas are intentional:

* ``InterviewQuestion.category`` enumerates system-design buckets, not
  coding/DSA buckets.
* ``InterviewQuestion.whiteboard_required`` flags questions that benefit
  from a sketch (most system-design prompts do). The flag is metadata for
  now; the front-end can later wire a whiteboard component to it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Question-side schemas (used by the question_generator agent)
# ---------------------------------------------------------------------------


class InterviewQuestion(BaseModel):
    """A single system-design / architecture question Vikram may ask.

    Attributes:
        question_id: Stable id, e.g. ``"q1"``, ``"q2"``. Used to correlate
            answers and per-question scores back to the source question.
        category: System-design topic bucket. Drives downstream UI grouping.
        prompt: The question text Vikram asks the candidate verbatim.
        difficulty: Calibrated difficulty band against the candidate's
            seniority — "easy" for a senior is a starter, "hard" for the
            same senior is a stretch.
        time_minutes_target: Soft budget for how long this question should
            take. The runtime uses this to decide when to wrap up.
        expected_topics: 3-6 short bullets the candidate is expected to
            cover for a strong answer (e.g. "consistent hashing",
            "write-through cache", "CAP trade-off"). Feeds the scorer.
        follow_ups: Pre-baked drill-down questions Vikram can use if the
            candidate handwaves (e.g. "Why not Postgres here?", "How do
            you handle a hot shard?").
        whiteboard_required: True if the question benefits from a sketch.
            Most system-design prompts are True; pure trade-off questions
            ("SQL vs NoSQL for X") may be False.
    """

    question_id: str = Field(description="Stable identifier within the interview, e.g. 'q1'.")
    category: Literal[
        "system_design",
        "scalability",
        "trade_offs",
        "database_design",
        "api_design",
        "distributed_systems",
    ]
    prompt: str = Field(description="The question text Vikram asks verbatim.")
    difficulty: Literal["easy", "medium", "hard"]
    time_minutes_target: int = Field(
        ge=2,
        le=45,
        description="Soft per-question time budget in minutes.",
    )
    expected_topics: list[str] = Field(
        description="3-6 short bullets the candidate should cover for a strong answer.",
    )
    follow_ups: list[str] = Field(
        description="Drill-down questions Vikram can use to push past handwaving.",
    )
    whiteboard_required: bool = Field(
        default=True,
        description=(
            "True if the question benefits from a sketch / diagram. The"
            " front-end can mount a whiteboard component when this is set."
        ),
    )


class InterviewQuestionSet(BaseModel):
    """The full set of questions Vikram will work through in one interview.

    Attributes:
        persona_name: Always ``"Vikram"`` — pinned literal so the orchestrator
            cannot accidentally route the wrong avatar.
        round_name: Human-readable round label.
        seniority: Candidate seniority bucket the questions are calibrated to.
        questions: 4-6 questions ordered easy -> hard. Junior candidates are
            given simpler data-modelling questions instead of full system
            designs (see prompts).
        total_minutes_target: Sum of per-question time budgets.
    """

    persona_name: Literal["Vikram"] = "Vikram"
    round_name: Literal["round_4_system_design"] = "round_4_system_design"
    seniority: Literal["fresher", "junior", "mid", "senior", "lead", "principal"]
    questions: list[InterviewQuestion] = Field(min_length=4, max_length=6)
    total_minutes_target: int = Field(ge=10, le=120)


# ---------------------------------------------------------------------------
# Runtime / transcript schemas (used by the interviewer_runtime agent)
# ---------------------------------------------------------------------------


class InterviewTurn(BaseModel):
    """One conversational exchange during the live interview.

    Attributes:
        question_id: The question this turn is part of (may be a follow-up
            to an earlier question).
        speaker: Who is talking — ``"vikram"`` (the AI avatar) or
            ``"candidate"``.
        text: The transcribed utterance.
        elapsed_seconds: Seconds since the interview started; helps the
            scorer reason about pacing.
    """

    question_id: str
    speaker: Literal["vikram", "candidate"]
    text: str
    elapsed_seconds: float = Field(ge=0.0)


class InterviewTranscript(BaseModel):
    """Full transcript of the interview, in turn order.

    Attributes:
        candidate_id: Stable candidate identifier from the pipeline.
        question_set: The questions Vikram planned to ask.
        turns: All conversational turns, oldest first.
        heygen_session_id: HeyGen streaming session id, for replay debugging.
    """

    candidate_id: str
    question_set: InterviewQuestionSet
    turns: list[InterviewTurn]
    heygen_session_id: str | None = None


# ---------------------------------------------------------------------------
# Scoring schemas (used by the scorer agent)
# ---------------------------------------------------------------------------


class PerQuestionScore(BaseModel):
    """Score for a single question within the interview.

    Attributes:
        question_id: Matches ``InterviewQuestion.question_id``.
        score: 0-100 score for this question.
        topics_covered: Subset of the question's ``expected_topics`` the
            candidate clearly addressed.
        notes: 1-2 sentence justification.
    """

    question_id: str
    score: int = Field(ge=0, le=100)
    topics_covered: list[str]
    notes: str


class InterviewResult(BaseModel):
    """Final, structured outcome of the round 4 interview with Vikram.

    The four sub-scores intentionally match the rubric Vikram is told to
    grade against in :data:`agents.tech_interviewer_2.prompts.SCORER_SYSTEM_PROMPT`.

    Attributes:
        candidate_id: Stable candidate identifier.
        persona_name: Always ``"Vikram"``.
        round_name: Always ``"round_4_system_design"``.
        overall_score: Weighted overall score (0-100).
        technical_depth_score: How deeply the candidate reasoned about the
            system internals (data flow, partitioning, replication, etc.).
        communication_score: Clarity, structure, and ability to explain
            choices to a non-omniscient interviewer.
        trade_off_awareness_score: Did they articulate trade-offs (CAP,
            cost vs latency, consistency vs availability, etc.) or just
            assert one option?
        ambiguity_handling_score: Did they ask clarifying questions, scope
            the problem, and state assumptions explicitly?
        per_question_scores: One :class:`PerQuestionScore` per question
            actually asked in the interview.
        strengths: 2-5 short bullets summarising what they did well.
        concerns: 0-5 short bullets summarising gaps / red flags.
        recommendation: ``"strong_hire"``, ``"hire"``, ``"no_hire"``, or
            ``"strong_no_hire"`` derived strictly from ``overall_score``
            per the thresholds in the scorer prompt.
        summary: 2-3 sentence narrative summary for the hiring manager.
    """

    candidate_id: str
    persona_name: Literal["Vikram"] = "Vikram"
    round_name: Literal["round_4_system_design"] = "round_4_system_design"
    overall_score: int = Field(ge=0, le=100)
    technical_depth_score: int = Field(ge=0, le=100)
    communication_score: int = Field(ge=0, le=100)
    trade_off_awareness_score: int = Field(ge=0, le=100)
    ambiguity_handling_score: int = Field(ge=0, le=100)
    per_question_scores: list[PerQuestionScore]
    strengths: list[str]
    concerns: list[str]
    recommendation: Literal["strong_hire", "hire", "no_hire", "strong_no_hire"]
    summary: str
