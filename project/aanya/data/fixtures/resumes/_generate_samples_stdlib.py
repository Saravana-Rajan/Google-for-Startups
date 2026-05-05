"""Dependency-free fallback generator for the sample resume PDFs.

Identical output set to ``_generate_samples.py`` but uses only the Python
standard library (no ``reportlab``). Useful in minimal environments such as
CI containers that have not yet installed the project dependencies.

Hand-rolls minimal PDF 1.4 documents (one page, single Helvetica font) with
correctly computed cross-reference offsets. The PDFs are pure ASCII and are
well-formed enough for Gemini's PDF reader and standard viewers.

Usage::

    python -m data.fixtures.resumes._generate_samples_stdlib
"""

from __future__ import annotations

from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent

# Layout constants (one column, US Letter).
PAGE_WIDTH = 612
PAGE_HEIGHT = 792
LEFT_MARGIN = 56
TOP_MARGIN = 740
LINE_HEIGHT = 13
FONT_SIZE = 10


def _escape_pdf_text(text: str) -> str:
    """Escape PDF string literal special characters."""
    return (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def _build_content_stream(lines: list[str]) -> bytes:
    """Build a PDF text-content stream that renders ``lines`` top-to-bottom."""
    parts = [
        "BT",
        f"/F1 {FONT_SIZE} Tf",
        f"{LINE_HEIGHT} TL",
        f"{LEFT_MARGIN} {TOP_MARGIN} Td",
    ]
    for i, line in enumerate(lines):
        escaped = _escape_pdf_text(line)
        if i == 0:
            parts.append(f"({escaped}) Tj")
        else:
            parts.append(f"T* ({escaped}) Tj")
    parts.append("ET")
    return ("\n".join(parts) + "\n").encode("latin-1")


def _build_pdf(lines: list[str]) -> bytes:
    """Assemble a minimal one-page PDF rendering ``lines``.

    The xref table offsets are computed exactly from the running byte count.
    """
    content = _build_content_stream(lines)

    objects: list[bytes] = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Count 1/Kids[3 0 R]>>",
        (
            f"<</Type/Page/Parent 2 0 R"
            f"/MediaBox[0 0 {PAGE_WIDTH} {PAGE_HEIGHT}]"
            f"/Resources<</Font<</F1 5 0 R>>>>"
            f"/Contents 4 0 R>>"
        ).encode("latin-1"),
        (
            f"<</Length {len(content)}>>\nstream\n".encode("latin-1")
            + content
            + b"endstream"
        ),
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]

    out = bytearray()
    out += b"%PDF-1.4\n"
    offsets: list[int] = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode("latin-1")
        out += body
        out += b"\nendobj\n"

    xref_offset = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode("latin-1")
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode("latin-1")
    out += (
        f"trailer\n<</Size {len(objects) + 1}/Root 1 0 R>>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode("latin-1")
    return bytes(out)


def _resume_strong() -> list[str]:
    """Strong-fit candidate: 4yr Python/FastAPI/PostgreSQL/AWS, IIT Bombay."""
    return [
        "PRIYA SHARMA",
        "Bengaluru, Karnataka  -  priya.sharma@example.com  -  +91-98765-43210",
        "github.com/priyasharma",
        "",
        "SUMMARY",
        "Backend engineer with 4 years of experience building Python microservices",
        "on AWS. Strong in FastAPI, PostgreSQL, and asynchronous systems. Owns",
        "services end-to-end from design through on-call.",
        "",
        "EXPERIENCE",
        "Senior Backend Engineer, Razorpay  -  Bengaluru  -  Jul 2023 to Present",
        "- Lead developer on FastAPI merchant-onboarding service handling 8M req/day.",
        "- Cut p95 latency from 420ms to 140ms via asyncio and connection pooling.",
        "- Migrated PostgreSQL schemas with zero downtime using logical replication.",
        "- Designed partitioning strategy for a 1.2 billion row table.",
        "- Owns CI/CD on GitHub Actions and AWS ECS Fargate deployments.",
        "",
        "Software Engineer, Freshworks  -  Chennai  -  Jun 2021 to Jun 2023",
        "- Built async data ingestion pipelines (asyncio, aiohttp) feeding ClickHouse.",
        "- Wrote and maintained 600+ tests; raised coverage from 41% to 88%.",
        "",
        "EDUCATION",
        "B.Tech, Computer Science and Engineering  -  IIT Bombay  -  2017 to 2021",
        "CGPA 8.5/10",
        "",
        "SKILLS",
        "Python, FastAPI, Django, PostgreSQL, Redis, AWS (ECS, RDS, S3, Lambda),",
        "Docker, Kubernetes, GitHub Actions, pytest, asyncio, SQLAlchemy, Linux.",
        "",
        "COMPENSATION",
        "Current CTC: 32 LPA  -  Notice period: 60 days",
    ]


def _resume_weak() -> list[str]:
    """Weak-fit candidate: 1yr Java/Spring, BSc Computer Apps."""
    return [
        "RANDOM CANDIDATE",
        "Hyderabad, Telangana  -  random.candidate@example.com  -  +91-90000-11111",
        "",
        "OBJECTIVE",
        "Looking for a challenging role in a reputed organization where I can",
        "utilize my skills and grow with the company.",
        "",
        "EXPERIENCE",
        "Associate Software Engineer, MidTier Solutions Pvt Ltd  -  Hyderabad",
        "Aug 2024 to Present",
        "- Worked on internal CRM module using Java 8 and Spring Boot.",
        "- Wrote SQL queries for MySQL reporting dashboards.",
        "- Participated in daily stand-ups and code reviews.",
        "",
        "EDUCATION",
        "B.Sc, Computer Applications  -  Osmania University, Hyderabad",
        "2020 to 2023, 62 percent",
        "",
        "SKILLS",
        "Java, Spring Boot, MySQL, HTML, CSS, MS Office,",
        "basic Python (coursework only).",
        "",
        "PROJECTS",
        "- College mini-project: Library management system in Java Swing.",
        "",
        "PERSONAL",
        "Languages: English, Telugu, Hindi.  Hobbies: Cricket, watching movies.",
    ]


def _resume_perfect() -> list[str]:
    """Exceptional fit: 3yr Python/FastAPI/Django/GCP, IIIT Hyderabad, OSS."""
    return [
        "VIKRAM KUMAR",
        "Hyderabad, Telangana  -  vikram@example.dev  -  +91-99887-66554",
        "github.com/vikramk  -  vikram.dev",
        "",
        "SUMMARY",
        "Backend engineer (3 years) specialising in Python web services on GCP.",
        "Maintainer of a popular open-source FastAPI extension (4.8k GitHub stars).",
        "Track record of shipping low-latency, well-tested systems and mentoring",
        "junior engineers.",
        "",
        "EXPERIENCE",
        "Backend Engineer, Postman  -  Bengaluru / Remote  -  Aug 2022 to Present",
        "- Designed and shipped the FastAPI collection-runner API on GCP Cloud Run,",
        "  Cloud SQL Postgres, and Pub/Sub. Serves 2M+ runs/day.",
        "- Cut cold-start latency 65% via asyncio connection pooling and tuned",
        "  Cloud Run min-instances per region.",
        "- Migrated a legacy Django monolith module to FastAPI with zero downtime;",
        "  led the design doc and on-call rotation.",
        "- Mentored 4 interns; 2 received full-time return offers.",
        "",
        "OPEN SOURCE",
        "- Maintainer of fastapi-pagination-pro (4.8k GitHub stars). Used by ~600",
        "  production projects; ships a release every ~6 weeks.",
        "- Active contributor to FastAPI core (12 merged PRs) and SQLAlchemy.",
        "",
        "EDUCATION",
        "B.Tech, Computer Science and Engineering  -  IIIT Hyderabad",
        "2018 to 2022, CGPA 9.1/10. Department rank 4. Dean's list every semester.",
        "",
        "SKILLS",
        "Python, FastAPI, Django, asyncio, PostgreSQL, Redis, GCP (Cloud Run,",
        "Cloud SQL, Pub/Sub, BigQuery, GKE), Docker, Terraform, pytest, mypy,",
        "OpenTelemetry, Linux.",
        "",
        "COMPENSATION",
        "Current CTC: 38 LPA  -  Notice period: 60 days (negotiable)",
    ]


def main() -> None:
    """Render the three sample PDFs to ``OUT_DIR``."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = [
        ("sample_python_dev_strong.pdf", _resume_strong()),
        ("sample_python_dev_weak.pdf", _resume_weak()),
        ("sample_python_dev_perfect.pdf", _resume_perfect()),
    ]
    for filename, lines in targets:
        out_path = OUT_DIR / filename
        out_path.write_bytes(_build_pdf(lines))
        print(f"wrote {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
