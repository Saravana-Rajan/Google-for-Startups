"""Unit tests for the Multi-Source Sourcer agent.

Every test stays offline: each sub-sourcer reads from a fixture file
shipped under ``aanya/data/fixtures/``. There are no live API calls.
"""

from __future__ import annotations

from typing import Any

import pytest

from aanya.agents.sourcer import (
    Candidate,
    dedup_candidates,
    run_sourcer,
    sourcer_agent,
)
from aanya.agents.sourcer.sources import (
    search_email_applications,
    search_github,
    search_linkedin,
    search_naukri,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def jd() -> dict[str, Any]:
    """A minimal refined JD used by every sub-sourcer."""
    return {
        "title": "Python Developer",
        "location": "Bengaluru, India",
        "primary_skill": "python",
        "primary_language": "python",
        "max_candidates": 25,
    }


# ---------------------------------------------------------------------------
# Per-channel tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_linkedin_returns_candidates(jd: dict[str, Any]) -> None:
    """LinkedIn fixture should yield 8 well-formed candidates."""
    results = await search_linkedin(jd)
    assert len(results) == 8
    assert all(isinstance(c, Candidate) for c in results)
    assert all(c.source == "linkedin" for c in results)
    # Spot-check one realistic Indian-market record.
    priya = next(c for c in results if c.name == "Priya Sharma")
    assert priya.email == "priya.sharma@example.com"
    assert "Python" in priya.skills
    assert priya.experience_years == 6.5


@pytest.mark.asyncio
async def test_search_naukri_returns_candidates(jd: dict[str, Any]) -> None:
    """Naukri RSS fixture should yield 6 candidates with parsed years."""
    results = await search_naukri(jd)
    assert len(results) == 6
    assert all(c.source == "naukri" for c in results)
    ishaan = next(c for c in results if c.name == "Ishaan Gupta")
    assert ishaan.email == "ishaan.gupta@example.com"
    assert ishaan.experience_years == 5.0
    assert ishaan.profile_url and ishaan.profile_url.startswith("https://www.naukri.com/")


@pytest.mark.asyncio
async def test_search_email_applications_returns_candidates(
    jd: dict[str, Any],
) -> None:
    """Email fixture should yield 4 application records."""
    results = await search_email_applications(jd)
    assert len(results) == 4
    assert all(c.source == "email" for c in results)
    nikhil = next(c for c in results if c.name == "Nikhil Verma")
    assert nikhil.email == "nikhil.verma@example.com"
    assert nikhil.resume_url is not None
    assert nikhil.experience_years == 5.0


@pytest.mark.asyncio
async def test_search_github_returns_candidates(jd: dict[str, Any]) -> None:
    """GitHub fixture should yield 5 profiles, two of which dupe vs LinkedIn."""
    results = await search_github(jd)
    assert len(results) == 5
    assert all(c.source == "github" for c in results)
    vikram = next(c for c in results if c.name == "Vikram Kumar")
    assert vikram.email == "vikram.kumar@example.com"
    assert vikram.profile_url == "https://github.com/vikram-kumar-dev"


# ---------------------------------------------------------------------------
# Dedup tests
# ---------------------------------------------------------------------------


def test_dedup_candidates_simple_two_dupes() -> None:
    """5 candidates with 2 distinct dupe pairs collapse to 3 unique people.

    The fixture sets up:
        - Priya (linkedin) and Priya (github)        -> 1 deduped
        - Vikram (linkedin) and Vikram (naukri)      -> 1 deduped
        - Anjali (linkedin)                          -> 1 unique
    """
    candidates = [
        Candidate(
            name="Priya Sharma",
            email="priya.sharma@example.com",
            phone="+91-9845012345",
            source="linkedin",
            profile_url="https://linkedin.com/in/priya",
            headline="Senior Python Developer",
            skills=["Python", "Django"],
            experience_years=6.5,
        ),
        Candidate(
            name="Priya Sharma",
            email="priya.sharma@example.com",
            source="github",
            profile_url="https://github.com/priyasharma-py",
            skills=["Python", "FastAPI"],
        ),
        Candidate(
            name="Vikram Kumar",
            email="vikram.kumar@example.com",
            phone="+91-9844512321",
            source="linkedin",
            profile_url="https://linkedin.com/in/vikram",
            headline="Backend Engineer",
            skills=["Python", "Go"],
            experience_years=4.0,
        ),
        Candidate(
            name="Vikram Kumar",
            email="vikram.kumar@example.com",
            source="naukri",
            profile_url="https://www.naukri.com/profile/vikram",
            skills=["Python", "Kubernetes"],
        ),
        Candidate(
            name="Anjali Reddy",
            email="anjali.reddy@example.com",
            source="linkedin",
            skills=["Python", "TensorFlow"],
        ),
    ]

    deduped = dedup_candidates(candidates)
    assert len(deduped) == 3

    by_name = {c.name: c for c in deduped}
    assert set(by_name) == {"Priya Sharma", "Vikram Kumar", "Anjali Reddy"}

    # The richer LinkedIn record should win for Priya, but the merge
    # should have folded in skills from GitHub.
    priya = by_name["Priya Sharma"]
    assert priya.source == "linkedin"
    assert "FastAPI" in priya.skills
    assert "Django" in priya.skills

    # raw_data should record the merged source.
    assert "github" in priya.raw_data.get("merged_from", {})


def test_dedup_falls_back_to_name_phone() -> None:
    """Email-less duplicates should still merge via (name, phone)."""
    candidates = [
        Candidate(
            name="Nikhil Verma",
            phone="+91-9900221144",
            source="linkedin",
            headline="Python dev",
        ),
        Candidate(
            name="Nikhil Verma",
            phone="9900221144",
            source="email",
            resume_url="gs://bucket/nikhil.pdf",
        ),
    ]
    deduped = dedup_candidates(candidates)
    assert len(deduped) == 1
    assert deduped[0].resume_url == "gs://bucket/nikhil.pdf"


def test_dedup_keeps_distinct_people() -> None:
    """Different emails must never collapse, even with the same name."""
    candidates = [
        Candidate(name="John Doe", email="a@example.com", source="linkedin"),
        Candidate(name="John Doe", email="b@example.com", source="github"),
    ]
    assert len(dedup_candidates(candidates)) == 2


# ---------------------------------------------------------------------------
# Orchestrator tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_sourcer_fans_out_and_dedups(jd: dict[str, Any]) -> None:
    """End-to-end fan-out: the four fixtures should merge to a known shape.

    Raw counts: 8 + 6 + 4 + 5 = 23.
    The LinkedIn and GitHub fixtures intentionally share Priya Sharma
    and Vikram Kumar, so the deduped count must be 23 - 2 = 21.
    """
    results = await run_sourcer(jd)
    assert len(results) == 21
    assert {c.source for c in results} >= {"linkedin", "naukri", "email", "github"}

    # Spot-check that the dedup actually merged Priya across LinkedIn + GitHub.
    priya = next(c for c in results if c.name == "Priya Sharma")
    assert "github" in priya.raw_data.get("merged_from", {})

    # And Vikram (the second LinkedIn + GitHub dupe) is also collapsed.
    vikram = next(c for c in results if c.name == "Vikram Kumar")
    assert "github" in vikram.raw_data.get("merged_from", {})


# ---------------------------------------------------------------------------
# ADK agent wiring
# ---------------------------------------------------------------------------


def test_sourcer_agent_exposed_with_correct_name() -> None:
    """The ADK agent must be instantiated and named ``sourcer``."""
    assert sourcer_agent is not None
    assert sourcer_agent.name == "sourcer"
    assert sourcer_agent.model == "gemini-2.5-flash"


def test_sourcer_agent_has_orchestration_tool() -> None:
    """The LlmAgent must expose at least one tool for sourcing."""
    assert sourcer_agent is not None
    tools = sourcer_agent.tools
    assert tools, "sourcer_agent must expose its orchestration tool"
