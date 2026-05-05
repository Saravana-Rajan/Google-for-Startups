"""JD Refiner agent — expands a recruiter brief into a structured JD.

Given a short free-text brief such as "3yr Python developer in Bangalore,
prefers FastAPI experience", this agent returns a fully structured
``RefinedJD`` Pydantic object that downstream agents (sourcer, resume
scorer, MCQ generator) consume directly.
"""

from __future__ import annotations

import os
from typing import Literal

from google.adk.agents.llm_agent import LlmAgent
from pydantic import BaseModel, Field

_MODEL: str = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")


class RefinedJD(BaseModel):
    """Structured representation of a job description.

    Every downstream HireJays agent (sourcer, resume scorer, MCQ generator,
    etc.) consumes this schema, so field names and value formats must be
    treated as a stable contract.
    """

    title: str = Field(description="Canonical job title, e.g. 'Senior Python Engineer'.")
    seniority: Literal["fresher", "junior", "mid", "senior", "lead", "principal"]
    experience_years_min: int = Field(ge=0, description="Minimum years of experience required.")
    experience_years_max: int = Field(ge=0, description="Maximum years of experience considered.")
    location: str = Field(description="Primary work location, e.g. 'Bangalore, India'.")
    employment_type: Literal["full_time", "contract", "internship"]
    remote_policy: Literal["onsite", "hybrid", "remote"]
    required_skills: list[str] = Field(description="Must-have technical skills.")
    preferred_skills: list[str] = Field(description="Nice-to-have technical skills.")
    qualifications: list[str] = Field(description="Education / certification requirements.")
    responsibilities: list[str] = Field(description="What the hire will be doing day-to-day.")
    # Stored as a 2-tuple so downstream salary logic can do range arithmetic
    # without dictionary lookups; serialized as a 2-element JSON array.
    salary_range_lpa: tuple[float, float] = Field(
        description="(min, max) annual cost-to-company in INR Lakhs Per Annum.",
    )
    keywords_for_sourcing: list[str] = Field(
        description="Boolean-search keywords for LinkedIn / Naukri sourcing.",
    )


_INSTRUCTION: str = """\
You are the JD Refiner for HireJays. Your job is to take a short recruiter
brief and produce a complete, well-structured job description as a
``RefinedJD`` JSON object.

Guidelines:
- Infer sensible defaults when the brief is silent (e.g. assume
  `full_time` and `hybrid` unless stated otherwise) but never invent a
  location or a skill that contradicts the brief.
- Map the requested years of experience to the right `seniority` bucket:
  0 → fresher, 1-2 → junior, 3-5 → mid, 6-9 → senior, 10-14 → lead,
  15+ → principal.
- Salary ranges are in INR Lakhs Per Annum. Use Indian-market benchmarks
  for the inferred seniority and location when the brief omits a number.
- `required_skills` are blocking must-haves; `preferred_skills` are
  bonuses. Do not duplicate between the two lists.
- `keywords_for_sourcing` should be search-optimised tokens recruiters
  paste into LinkedIn / Naukri (e.g. "FastAPI", "Django REST",
  "Python 3.11"), not full sentences.
- Respond with the structured object only. Do not add commentary.
"""


jd_refiner_agent: LlmAgent = LlmAgent(
    name="jd_refiner",
    model=_MODEL,
    description=(
        "Expands a short recruiter brief into a fully structured job"
        " description used by all downstream sourcing and screening agents."
    ),
    instruction=_INSTRUCTION,
    output_schema=RefinedJD,
    output_key="refined_jd",
    # output_schema disables LLM-controlled transfer; pin both flags so the
    # agent runs in SingleFlow and never tries to delegate.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)
