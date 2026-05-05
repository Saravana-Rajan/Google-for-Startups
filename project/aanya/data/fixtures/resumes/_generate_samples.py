"""Generate sample resume PDFs used as test fixtures for the Resume Scorer.

Run once (or any time you change the content) to materialise three deterministic
PDFs into this directory:

  * ``sample_python_dev_strong.pdf``    Priya Sharma  - strong fit
  * ``sample_python_dev_weak.pdf``      Random Candidate - weak fit
  * ``sample_python_dev_perfect.pdf``   Vikram Kumar  - exceptional fit

The PDFs are intentionally compact (one page each) so they are cheap to upload
to Gemini during integration tests. They contain realistic Indian-context
conventions (CGPA on /10, lakhs notation, BTech / IIT institutes) so the
scorer can be calibrated against them.

Usage::

    python -m data.fixtures.resumes._generate_samples
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

OUT_DIR = Path(__file__).resolve().parent


def _styles() -> dict[str, ParagraphStyle]:
    """Return a small named stylesheet for resume rendering."""
    base = getSampleStyleSheet()
    return {
        "name": ParagraphStyle(
            "Name",
            parent=base["Title"],
            fontSize=18,
            spaceAfter=4,
            leading=22,
        ),
        "contact": ParagraphStyle(
            "Contact",
            parent=base["Normal"],
            fontSize=9,
            textColor="#444444",
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontSize=12,
            spaceBefore=8,
            spaceAfter=4,
            textColor="#222222",
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontSize=10,
            leading=13,
            spaceAfter=3,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["Normal"],
            fontSize=10,
            leading=13,
            leftIndent=14,
            bulletIndent=2,
            spaceAfter=2,
        ),
    }


def _bullet(text: str, styles: dict[str, ParagraphStyle]) -> Paragraph:
    return Paragraph(f"&bull; {text}", styles["bullet"])


def _section(title: str, styles: dict[str, ParagraphStyle]) -> Paragraph:
    return Paragraph(title.upper(), styles["h2"])


def _build_doc(path: Path, story: list) -> None:
    """Render ``story`` to a single-page-ish PDF at ``path``."""
    doc = SimpleDocTemplate(
        str(path),
        pagesize=LETTER,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=path.stem,
        author="HireJays fixtures",
    )
    doc.build(story)


def _resume_strong(styles: dict[str, ParagraphStyle]) -> list:
    """Strong-fit candidate: 4yr Python/FastAPI/PostgreSQL/AWS, IIT Bombay."""
    s = styles
    return [
        Paragraph("Priya Sharma", s["name"]),
        Paragraph(
            "Bengaluru, Karnataka &bull; priya.sharma@example.com &bull; "
            "+91-98765-43210 &bull; github.com/priyasharma",
            s["contact"],
        ),
        _section("Summary", s),
        Paragraph(
            "Backend engineer with 4 years of experience building Python "
            "microservices on AWS. Strong in FastAPI, PostgreSQL, and "
            "asynchronous systems. Comfortable owning services end-to-end "
            "from design through on-call.",
            s["body"],
        ),
        _section("Experience", s),
        Paragraph(
            "<b>Senior Backend Engineer, Razorpay</b> &mdash; Bengaluru "
            "(Jul 2023 - Present)",
            s["body"],
        ),
        _bullet(
            "Lead developer on a FastAPI-based merchant onboarding service "
            "handling 8M requests/day; cut p95 latency from 420ms to 140ms.",
            s,
        ),
        _bullet(
            "Migrated PostgreSQL schemas with zero downtime using logical "
            "replication; designed partitioning strategy for 1.2B-row table.",
            s,
        ),
        _bullet(
            "Owns CI/CD on GitHub Actions and AWS ECS Fargate deployments.",
            s,
        ),
        Paragraph(
            "<b>Software Engineer, Freshworks</b> &mdash; Chennai "
            "(Jun 2021 - Jun 2023)",
            s["body"],
        ),
        _bullet(
            "Built async data ingestion pipelines in Python (asyncio, aiohttp) "
            "feeding ClickHouse for product analytics.",
            s,
        ),
        _bullet(
            "Wrote and maintained 600+ unit/integration tests; raised service "
            "coverage from 41% to 88%.",
            s,
        ),
        _section("Education", s),
        Paragraph(
            "<b>B.Tech, Computer Science and Engineering</b> &mdash; "
            "IIT Bombay (2017 - 2021), CGPA 8.5/10",
            s["body"],
        ),
        _section("Skills", s),
        Paragraph(
            "Python, FastAPI, Django, PostgreSQL, Redis, AWS (ECS, RDS, S3, "
            "Lambda), Docker, Kubernetes, GitHub Actions, pytest, asyncio, "
            "SQLAlchemy, Alembic, Linux.",
            s["body"],
        ),
        _section("Compensation", s),
        Paragraph(
            "Current CTC: 32 LPA &bull; Notice period: 60 days",
            s["body"],
        ),
    ]


def _resume_weak(styles: dict[str, ParagraphStyle]) -> list:
    """Weak-fit candidate: 1yr Java/Spring, BSc Computer Apps, mostly mismatched."""
    s = styles
    return [
        Paragraph("Random Candidate", s["name"]),
        Paragraph(
            "Hyderabad, Telangana &bull; random.candidate@example.com &bull; "
            "+91-90000-11111",
            s["contact"],
        ),
        _section("Objective", s),
        Paragraph(
            "Looking for a challenging role in a reputed organization where I "
            "can utilize my skills and grow with the company.",
            s["body"],
        ),
        _section("Experience", s),
        Paragraph(
            "<b>Associate Software Engineer, MidTier Solutions Pvt Ltd</b> "
            "&mdash; Hyderabad (Aug 2024 - Present)",
            s["body"],
        ),
        _bullet(
            "Worked on internal CRM module using Java 8 and Spring Boot.",
            s,
        ),
        _bullet(
            "Wrote SQL queries for MySQL reporting dashboards.",
            s,
        ),
        _bullet(
            "Participated in daily stand-ups and code reviews.",
            s,
        ),
        _section("Education", s),
        Paragraph(
            "<b>B.Sc, Computer Applications</b> &mdash; "
            "Osmania University, Hyderabad (2020 - 2023), 62%",
            s["body"],
        ),
        _section("Skills", s),
        Paragraph(
            "Java, Spring Boot, MySQL, HTML, CSS, MS Office, basic Python "
            "(coursework only).",
            s["body"],
        ),
        _section("Projects", s),
        _bullet(
            "College mini-project: Library management system in Java Swing.",
            s,
        ),
        _section("Personal", s),
        Paragraph(
            "Languages: English, Telugu, Hindi &bull; Hobbies: Cricket, "
            "watching movies.",
            s["body"],
        ),
    ]


def _resume_perfect(styles: dict[str, ParagraphStyle]) -> list:
    """Exceptional fit: 3yr Python/FastAPI/Django/GCP, IIIT Hyderabad, OSS."""
    s = styles
    return [
        Paragraph("Vikram Kumar", s["name"]),
        Paragraph(
            "Hyderabad, Telangana &bull; vikram@example.dev &bull; "
            "+91-99887-66554 &bull; github.com/vikramk &bull; vikram.dev",
            s["contact"],
        ),
        _section("Summary", s),
        Paragraph(
            "Backend engineer (3 years) specialising in Python web services on "
            "GCP. Maintainer of a popular open-source FastAPI extension "
            "(4.8k GitHub stars). Track record of shipping low-latency, "
            "highly-tested systems and mentoring junior engineers.",
            s["body"],
        ),
        _section("Experience", s),
        Paragraph(
            "<b>Backend Engineer, Postman</b> &mdash; Bengaluru / Remote "
            "(Aug 2022 - Present)",
            s["body"],
        ),
        _bullet(
            "Designed and shipped the FastAPI-based collection-runner API "
            "(GCP Cloud Run, Cloud SQL Postgres, Pub/Sub) serving 2M+ runs/day.",
            s,
        ),
        _bullet(
            "Cut cold-start latency 65% by introducing asyncio-based connection "
            "pooling and tuning Cloud Run min-instances per region.",
            s,
        ),
        _bullet(
            "Migrated a legacy Django monolith module to FastAPI without user-"
            "visible downtime; led the design doc and on-call rotation.",
            s,
        ),
        _bullet(
            "Mentored 4 interns; 2 received full-time return offers.",
            s,
        ),
        _section("Open Source", s),
        _bullet(
            "Maintainer of <i>fastapi-pagination-pro</i> (4.8k stars on GitHub). "
            "Used by ~600 production projects; ship a release every ~6 weeks.",
            s,
        ),
        _bullet(
            "Active contributor to FastAPI core (12 merged PRs) and SQLAlchemy.",
            s,
        ),
        _section("Education", s),
        Paragraph(
            "<b>B.Tech, Computer Science and Engineering</b> &mdash; "
            "IIIT Hyderabad (2018 - 2022), CGPA 9.1/10. "
            "Department rank 4. Dean's list every semester.",
            s["body"],
        ),
        _section("Skills", s),
        Paragraph(
            "Python, FastAPI, Django, asyncio, PostgreSQL, Redis, GCP "
            "(Cloud Run, Cloud SQL, Pub/Sub, BigQuery, GKE), Docker, "
            "Terraform, pytest, mypy, OpenTelemetry, Linux.",
            s["body"],
        ),
        _section("Compensation", s),
        Paragraph(
            "Current CTC: 38 LPA &bull; Notice period: 60 days (negotiable)",
            s["body"],
        ),
    ]


def main() -> None:
    """Render all three sample resumes to ``OUT_DIR``."""
    styles = _styles()
    targets = [
        ("sample_python_dev_strong.pdf", _resume_strong(styles)),
        ("sample_python_dev_weak.pdf", _resume_weak(styles)),
        ("sample_python_dev_perfect.pdf", _resume_perfect(styles)),
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, story in targets:
        out_path = OUT_DIR / filename
        _build_doc(out_path, story)
        print(f"wrote {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
