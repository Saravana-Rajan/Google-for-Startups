"""Pydantic schema for the Resume Scorer agent's structured output.

Defines :class:`ResumeScore`, the contract returned by the scorer agent.
The schema is what the ADK ``LlmAgent`` enforces via ``output_schema`` and what
downstream agents (e.g. the shortlister, scheduler) consume.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ResumeScore(BaseModel):
    """Structured score for a single candidate's resume against a refined JD.

    All numeric scores are integers in ``[0, 100]``. ``recommendation`` is a
    derived qualitative bucket and must agree with ``overall_score`` per the
    thresholds defined in the system prompt (>=80 shortlist, 60-79 maybe,
    <60 reject).

    Attributes:
        overall_score: Weighted overall fit score for the candidate (0-100).
        skills_score: How well the candidate's skills match required skills.
        experience_score: Relevance and depth of professional experience.
        education_score: Education credential strength relative to the role.
        culture_fit_score: Soft signals (communication, ownership, alignment).
        reasoning: 2-3 sentence justification for the overall score.
        strengths: 3-5 short bullet points highlighting what the candidate
            brings to the role.
        concerns: 0-5 short bullet points about gaps, risks, or red flags.
        matched_skills: JD-required skills the candidate clearly demonstrates.
        missing_skills: JD-required skills the candidate does not demonstrate.
        recommendation: Hiring recommendation derived from ``overall_score``.
    """

    overall_score: int = Field(ge=0, le=100)
    skills_score: int = Field(ge=0, le=100)
    experience_score: int = Field(ge=0, le=100)
    education_score: int = Field(ge=0, le=100)
    culture_fit_score: int = Field(ge=0, le=100)
    reasoning: str
    strengths: list[str]
    concerns: list[str]
    matched_skills: list[str]
    missing_skills: list[str]
    recommendation: Literal["shortlist", "maybe", "reject"]
