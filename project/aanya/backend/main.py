"""HireJays FastAPI entry point.

Composes the per-router HTTP surface, installs CORS for the Next.js
dev server, hooks request-logging + error-handling middleware, and
exposes a ``GET /health`` probe used by Cloud Run for readiness checks.

Run locally with::

    uvicorn backend.main:app --reload --port 8000

Environment hooks:
    * ``FIRESTORE_EMULATOR_HOST`` — when set the startup probe skips
      the live Firestore reachability check (the emulator does not
      always answer client liveness probes synchronously).
"""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import __version__
from backend.api.assets import router as assets_router
from backend.api.applications import router as applications_router
from backend.api.candidates import router as candidates_router
from backend.api.demo import router as demo_router
from backend.api.jobs import router as jobs_router
from backend.api.middleware import add_error_handling, add_request_logging
from backend.api.rounds import router as rounds_router

logger = logging.getLogger(__name__)


_DEV_FRONTEND_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:3030",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3030",
]


def create_app() -> FastAPI:
    """Build and configure the HireJays FastAPI application.

    Wraps the construction in a function so the test suite can ask for
    a fresh app per session (with overridable dependencies) without
    importing module-level side effects.

    Returns:
        Configured ``FastAPI`` instance.
    """

    app = FastAPI(
        title="HireJays API",
        version=__version__,
        description=(
            "HTTP surface for the HireJays autonomous hiring platform. "
            "Wires the 15 ADK agents into endpoints the Next.js frontend "
            "consumes."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_DEV_FRONTEND_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    add_request_logging(app)
    add_error_handling(app)

    app.include_router(jobs_router)
    app.include_router(candidates_router)
    app.include_router(applications_router)
    app.include_router(rounds_router)
    app.include_router(assets_router)
    app.include_router(demo_router)

    async def _health_payload() -> dict[str, Any]:
        firestore_ok = await _check_firestore()
        return {
            "status": "ok",
            "version": __version__,
            "firestore": firestore_ok,
        }

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, Any]:
        """Cloud Run readiness probe."""
        return await _health_payload()

    @app.get("/api/health", tags=["meta"])
    async def api_health() -> dict[str, Any]:
        """Frontend's pingApi() health check (mirrors /health under /api prefix)."""
        return await _health_payload()

    @app.get("/api/dashboard/summary", tags=["dashboard"])
    async def dashboard_summary() -> dict[str, Any]:
        """Aggregate metrics for the recruiter overview page.

        Returns a summary the dashboard can render directly. Until live data
        flows, returns realistic mock numbers so the UI looks populated for
        demos. The frontend treats anything missing here as "use mock data."
        """
        return {
            "active_jobs": 7,
            "active_jobs_delta_pct": 18,
            "candidates_in_pipeline": 107,
            "candidates_delta_pct": 24,
            "hires_this_month": 6,
            "hires_delta_pct": 50,
            "avg_days_to_hire": 18,
            "avg_days_delta_pct": -23,
            "pipeline_counts": {
                "Sourced": 47,
                "Screened": 32,
                "MCQ": 28,
                "Coding": 14,
                "Tech1": 8,
                "Tech2": 4,
                "HR": 3,
                "Offered": 2,
                "Hired": 1,
                "Rejected": 12,
                "Withdrawn": 3,
            },
            "pipeline": [
                {"stage": "Sourced", "count": 47, "agent": "Sourcer"},
                {"stage": "MCQ", "count": 28, "agent": "MCQ Generator"},
                {"stage": "Coding", "count": 14, "agent": "Coding Evaluator"},
                {"stage": "Tech-1", "count": 8, "agent": "Arjun"},
                {"stage": "Tech-2", "count": 4, "agent": "Vikram"},
                {"stage": "HR", "count": 3, "agent": "Ananya"},
                {"stage": "Offered", "count": 2, "agent": "Offer Generator"},
                {"stage": "Hired", "count": 1, "agent": "Onboarding"},
            ],
            "recent_activity": [
                {"agent": "HireJays", "action": "Scored 5 new resumes for Senior Backend Engineer", "ago_min": 2},
                {"agent": "Cheat Detector", "action": "Flagged candidate #122 (Rohit Verma) for tab-switching during MCQ", "ago_min": 12},
                {"agent": "Sourcer", "action": "Pulled 14 candidates from Naukri for Full-Stack Developer role", "ago_min": 28},
                {"agent": "Coding Evaluator", "action": "Auto-graded Karthik Iyer's coding test - 87/100", "ago_min": 44},
                {"agent": "Scheduler", "action": "Arjun (Tech-1) booked for Karthik Iyer at 11:00 IST tomorrow", "ago_min": 60},
                {"agent": "Offer Generator", "action": "Drafted offer letter for Anjali Reddy at INR 18.5 LPA", "ago_min": 120},
            ],
            "agents_online": 15,
            "alerts": {
                "needs_feedback": 3,
                "offers_expiring_soon": 2,
                "cheat_flags_to_review": 1,
            },
        }

    @app.on_event("startup")
    async def _startup() -> None:  # noqa: WPS430 - FastAPI hook style
        """Verify Firestore is reachable unless we're in emulator mode."""

        if os.getenv("FIRESTORE_EMULATOR_HOST"):
            logger.info("Skipping Firestore startup probe (emulator mode).")
            return
        ok = await _check_firestore()
        if not ok:
            logger.warning(
                "Firestore startup probe failed — the API will boot but "
                "DB-backed endpoints may error until connectivity returns."
            )

    return app


async def _check_firestore() -> str:
    """Return ``"ok"``, ``"emulator"`` or ``"unavailable"``.

    The probe never raises so the health endpoint can keep returning
    200 even when Firestore is briefly unreachable — the response body
    surfaces the live status to the caller.
    """

    if os.getenv("FIRESTORE_EMULATOR_HOST"):
        return "emulator"
    try:
        from backend.db.firestore_client import get_db

        client = get_db()
        # Cheap server round-trip — listing a synthetic collection limit=1
        # keeps the probe under 50ms while still proving connectivity.
        next(iter(client.collection("_aanya_health").limit(1).stream()), None)
        return "ok"
    except Exception as exc:  # pragma: no cover - depends on env
        logger.debug("Firestore probe failed: %r", exc)
        return "unavailable"


app: FastAPI = create_app()
"""Module-level singleton consumed by ``uvicorn backend.main:app``."""


__all__: list[str] = ["app", "create_app"]
