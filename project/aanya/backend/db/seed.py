"""Generate deterministic sample data for local development.

Running ``python -m backend.db.seed`` produces ``data/seed.json`` with:

    * 1 RefinedJD ("3yr Python developer Bangalore")
    * 1 Job using that RefinedJD
    * 5 Candidates (Indian names, mixed sources)
    * 12 Assets (5 laptops, 4 mice, 3 keyboards, all available)

The script never touches Firestore — it is a pure file-writer used by
unit tests, the dashboard mock mode, and the ADK eval harness.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from backend.db.schema import (
    Asset,
    Candidate,
    Job,
    RefinedJD,
)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# All seed timestamps are pinned so the generated JSON is deterministic
# byte-for-byte across runs (helpful for diffing / snapshot tests).
_SEED_TS: datetime = datetime(2026, 5, 5, 12, 0, 0, tzinfo=timezone.utc)
_SEED_PURCHASE_DATE: date = date(2025, 11, 1)

_PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
_OUTPUT_PATH: Path = _PROJECT_ROOT / "data" / "seed.json"


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def build_refined_jd() -> RefinedJD:
    """Return the canonical "3yr Python dev, Bangalore" RefinedJD.

    Returns:
        A populated :class:`RefinedJD` instance.
    """

    return RefinedJD(
        id="jd_python_3yr_blr",
        created_at=_SEED_TS,
        updated_at=_SEED_TS,
        title="Python Backend Engineer",
        seniority="mid",
        experience_years_min=3,
        experience_years_max=5,
        location="Bangalore, India",
        employment_type="full_time",
        remote_policy="hybrid",
        required_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "Git"],
        preferred_skills=["GCP", "Firestore", "Pydantic v2", "Async Python"],
        qualifications=["B.E./B.Tech in CS or equivalent practical experience"],
        responsibilities=[
            "Design and ship REST APIs in FastAPI.",
            "Own Postgres data models and migrations.",
            "Write unit + integration tests for every PR.",
            "Collaborate with frontend on Next.js dashboards.",
        ],
        salary_range_lpa=(14.0, 22.0),
        keywords_for_sourcing=[
            "Python",
            "FastAPI",
            "Django REST",
            "PostgreSQL",
            "Backend Engineer",
            "Bangalore",
        ],
    )


def build_job(refined_jd: RefinedJD) -> Job:
    """Return a Job referencing the seeded RefinedJD.

    Args:
        refined_jd: The seeded job description.

    Returns:
        A populated :class:`Job` instance.
    """

    return Job(
        id="job_python_3yr_blr_001",
        created_at=_SEED_TS,
        updated_at=_SEED_TS,
        title=refined_jd.title,
        refined_jd_id=refined_jd.id,
        recruiter_id="user_recruiter_priya",
        hiring_manager_id="user_hm_arjun",
        status="open",
        salary_min_lpa=refined_jd.salary_range_lpa[0],
        salary_max_lpa=refined_jd.salary_range_lpa[1],
        location=refined_jd.location,
        openings_count=2,
    )


def build_candidates() -> list[Candidate]:
    """Return five sample candidates spanning each sourcing channel.

    Returns:
        List of five :class:`Candidate` instances.
    """

    samples: list[dict[str, Any]] = [
        {
            "id": "cand_aarav_sharma",
            "name": "Aarav Sharma",
            "email": "aarav.sharma@example.com",
            "phone": "+91-9876500001",
            "source": "linkedin",
            "source_url": "https://www.linkedin.com/in/aarav-sharma-aanya/",
            "linkedin_url": "https://www.linkedin.com/in/aarav-sharma-aanya/",
            "headline": "Backend engineer | Python, FastAPI, GCP",
            "location": "Bangalore, India",
            "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
            "experience_years": 3.5,
        },
        {
            "id": "cand_diya_iyer",
            "name": "Diya Iyer",
            "email": "diya.iyer@example.com",
            "phone": "+91-9876500002",
            "source": "naukri",
            "source_url": "https://www.naukri.com/profile/diya-iyer",
            "headline": "Full-stack developer | Python + React",
            "location": "Bangalore, India",
            "skills": ["Python", "Django", "React", "MySQL"],
            "experience_years": 4.0,
        },
        {
            "id": "cand_rohan_menon",
            "name": "Rohan Menon",
            "email": "rohan.menon@example.com",
            "source": "github",
            "source_url": "https://github.com/rohan-menon",
            "github_url": "https://github.com/rohan-menon",
            "headline": "Open-source maintainer; FastAPI + Postgres",
            "location": "Kochi, India",
            "skills": ["Python", "FastAPI", "SQLAlchemy", "Pytest"],
            "experience_years": 3.0,
        },
        {
            "id": "cand_isha_reddy",
            "name": "Isha Reddy",
            "email": "isha.reddy@example.com",
            "phone": "+91-9876500004",
            "source": "email",
            "headline": "Backend engineer; ex-fintech",
            "location": "Hyderabad, India",
            "skills": ["Python", "Flask", "Redis", "AWS"],
            "experience_years": 5.0,
        },
        {
            "id": "cand_kabir_nair",
            "name": "Kabir Nair",
            "email": "kabir.nair@example.com",
            "phone": "+91-9876500005",
            "source": "direct",
            "headline": "Recent grad with 1yr internship; eager learner",
            "location": "Bangalore, India",
            "skills": ["Python", "FastAPI", "Pydantic"],
            "experience_years": 1.5,
        },
    ]

    return [
        Candidate(
            created_at=_SEED_TS,
            updated_at=_SEED_TS,
            status="new",
            raw_source_data={"seed": True, "source": data["source"]},
            **data,
        )
        for data in samples
    ]


def build_assets() -> list[Asset]:
    """Return 12 inventory assets, all ``status='available'``.

    Mix:
        * 5 laptops
        * 4 mice
        * 3 keyboards

    Returns:
        List of twelve :class:`Asset` instances.
    """

    laptops: list[dict[str, Any]] = [
        {"serial_number": "LPT-2025-001", "brand": "Apple", "model": "MacBook Pro 14 M4"},
        {"serial_number": "LPT-2025-002", "brand": "Apple", "model": "MacBook Pro 14 M4"},
        {"serial_number": "LPT-2025-003", "brand": "Dell", "model": "XPS 15 9540"},
        {"serial_number": "LPT-2025-004", "brand": "Lenovo", "model": "ThinkPad X1 Carbon Gen 12"},
        {"serial_number": "LPT-2025-005", "brand": "HP", "model": "EliteBook 840 G11"},
    ]
    mice: list[dict[str, Any]] = [
        {"serial_number": "MSE-2025-001", "brand": "Logitech", "model": "MX Master 3S"},
        {"serial_number": "MSE-2025-002", "brand": "Logitech", "model": "MX Master 3S"},
        {"serial_number": "MSE-2025-003", "brand": "Apple", "model": "Magic Mouse 2"},
        {"serial_number": "MSE-2025-004", "brand": "Microsoft", "model": "Sculpt Ergonomic"},
    ]
    keyboards: list[dict[str, Any]] = [
        {"serial_number": "KBD-2025-001", "brand": "Logitech", "model": "MX Keys S"},
        {"serial_number": "KBD-2025-002", "brand": "Apple", "model": "Magic Keyboard"},
        {"serial_number": "KBD-2025-003", "brand": "Keychron", "model": "K2 V2"},
    ]

    assets: list[Asset] = []
    counter = 0
    for kind, items in (("laptop", laptops), ("mouse", mice), ("keyboard", keyboards)):
        for item in items:
            counter += 1
            assets.append(
                Asset(
                    id=f"asset_{kind}_{counter:03d}",
                    created_at=_SEED_TS,
                    updated_at=_SEED_TS,
                    type=kind,  # type: ignore[arg-type]
                    purchase_date=_SEED_PURCHASE_DATE,
                    status="available",
                    notes="Seeded inventory.",
                    **item,
                )
            )
    return assets


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def build_seed_payload() -> dict[str, Any]:
    """Assemble the full seed dataset into a JSON-safe dict.

    Returns:
        Mapping with one top-level key per collection.
    """

    refined_jd = build_refined_jd()
    job = build_job(refined_jd)
    candidates = build_candidates()
    assets = build_assets()

    return {
        "refined_jds": [refined_jd.model_dump(mode="json")],
        "jobs": [job.model_dump(mode="json")],
        "candidates": [c.model_dump(mode="json") for c in candidates],
        "assets": [a.model_dump(mode="json") for a in assets],
    }


def write_seed(output_path: Path = _OUTPUT_PATH) -> Path:
    """Write the seed payload to disk.

    Args:
        output_path: File destination. Defaults to ``project/aanya/data/seed.json``.

    Returns:
        The path that was written, for the caller to log.
    """

    payload = build_seed_payload()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return output_path


def main() -> None:
    """Module CLI entry point."""

    written = write_seed()
    print(f"Wrote seed dataset to {written}")  # noqa: T201 — CLI-only print


if __name__ == "__main__":
    main()
