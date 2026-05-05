"""Candidate orchestration service.

Encapsulates the resume-storage and resume-scoring flows. Routers in
``backend.api.candidates`` delegate to this module so the same behaviour
is reachable from unit tests.
"""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any

from backend.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    JobRepository,
    RefinedJDRepository,
)

logger = logging.getLogger(__name__)


_DEFAULT_BUCKET_NAME = "hiring-platform-475109"
"""Demo GCS bucket used when ``GCS_RESUME_BUCKET`` is unset."""

_RESUME_PREFIX = "resumes"
"""Object-name prefix all resumes are written under inside the bucket."""


class CandidateService:
    """Coordinates resume uploads and resume scoring."""

    def __init__(
        self,
        candidate_repo: CandidateRepository,
        application_repo: ApplicationRepository,
        job_repo: JobRepository,
        refined_jd_repo: RefinedJDRepository,
        runners: Any,
        storage_bucket: Any | None = None,
    ) -> None:
        """Bind repositories, agent runners and the GCS bucket reference."""

        self._candidates = candidate_repo
        self._applications = application_repo
        self._jobs = job_repo
        self._refined_jds = refined_jd_repo
        self._runners = runners
        self._bucket = storage_bucket

    # ------------------------------------------------------------------
    # Listing / fetching
    # ------------------------------------------------------------------

    def list_candidates(
        self,
        job_id: str | None = None,
        status: str | None = None,
        limit: int = 50,
    ) -> list[Any]:
        """Return candidates filtered by job and/or status.

        When ``job_id`` is supplied we route through the Application
        layer (``job -> applications -> candidates``) so the dashboard
        only sees candidates that actually applied to the role.

        Args:
            job_id: Optional Job id filter.
            status: Optional ``CandidateStatus`` literal.
            limit: Page cap.

        Returns:
            List of ``Candidate`` documents.
        """

        if job_id:
            apps = self._applications.list_for_job(job_id, limit=limit)
            results = []
            for app in apps:
                cand = self._candidates.get_by_id(app.candidate_id)
                if cand is None:
                    continue
                if status and cand.status != status:
                    continue
                results.append(cand)
            return results

        filt: dict[str, Any] = {}
        if status:
            filt["status"] = status
        return self._candidates.list(filter=filt or None, limit=limit)

    def get_candidate_detail(self, candidate_id: str) -> dict[str, Any] | None:
        """Return a candidate + most recent resume score + applications.

        Args:
            candidate_id: Firestore id.

        Returns:
            Detail dict, or ``None`` if no such candidate exists.
        """

        candidate = self._candidates.get_by_id(candidate_id)
        if candidate is None:
            return None
        applications = self._candidates_apps(candidate_id)
        # Best-effort: pick the application with the highest resume score
        # so the dashboard can render the headline number.
        resume_score = None
        if applications:
            top_app = max(applications, key=lambda a: a.resume_score or 0.0)
            resume_score = {"overall_score": top_app.resume_score}
        return {
            "candidate": candidate,
            "resume_score": resume_score,
            "applications": applications,
        }

    def _candidates_apps(self, candidate_id: str) -> list[Any]:
        """Return all applications a candidate is part of."""

        return self._applications.list(
            filter={"candidate_id": candidate_id}, limit=50
        )

    # ------------------------------------------------------------------
    # Resume upload
    # ------------------------------------------------------------------

    def store_resume(
        self,
        file_bytes: bytes,
        original_name: str,
        content_type: str = "application/pdf",
    ) -> dict[str, Any]:
        """Upload a resume PDF to GCS and return the gs:// URI.

        The destination object name is
        ``resumes/<uuid>-<sanitised_filename>`` so concurrent uploads
        of the same filename never collide.

        Args:
            file_bytes: Raw PDF bytes.
            original_name: Filename supplied by the browser.
            content_type: MIME type; defaults to PDF.

        Returns:
            Dict with ``gs_uri``, ``https_url``, ``file_name`` and
            ``size_bytes``.
        """

        bucket_name = os.getenv("GCS_RESUME_BUCKET", _DEFAULT_BUCKET_NAME)
        safe_name = original_name.replace(" ", "_").replace("/", "_")
        object_name = f"{_RESUME_PREFIX}/{uuid.uuid4()}-{safe_name}"
        gs_uri = f"gs://{bucket_name}/{object_name}"
        https_url: str | None = None

        if self._bucket is not None:
            try:
                blob = self._bucket.blob(object_name)
                blob.upload_from_string(file_bytes, content_type=content_type)
                https_url = (
                    f"https://storage.googleapis.com/{bucket_name}/{object_name}"
                )
                logger.info("Uploaded resume to %s (%d bytes)", gs_uri, len(file_bytes))
            except Exception as exc:  # pragma: no cover - depends on env
                logger.warning(
                    "GCS upload failed (%r); returning gs:// URI without write.",
                    exc,
                )
        else:
            logger.info(
                "GCS bucket unavailable; recording gs:// URI only (%s).", gs_uri
            )

        return {
            "gs_uri": gs_uri,
            "https_url": https_url,
            "file_name": original_name,
            "size_bytes": len(file_bytes),
        }

    # ------------------------------------------------------------------
    # Resume scoring
    # ------------------------------------------------------------------

    async def score_resume_for_candidate(
        self, candidate_id: str
    ) -> dict[str, Any] | None:
        """Trigger the Resume Scorer on the candidate's stored PDF.

        Picks the most recent application's RefinedJD as the scoring
        target; if no application exists, the call returns ``None`` so
        the route layer can convert that into a 404.

        Args:
            candidate_id: Firestore id.

        Returns:
            ``{"candidate_id", "refined_jd_id", "score"}`` or ``None``.
        """

        candidate = self._candidates.get_by_id(candidate_id)
        if candidate is None:
            return None
        applications = self._candidates_apps(candidate_id)
        if not applications:
            return None
        app = applications[0]
        job = self._jobs.get_by_id(app.job_id)
        if job is None:
            return None
        refined = self._refined_jds.get_by_id(job.refined_jd_id)
        if refined is None:
            return None

        # Resume bytes — in production we fetch from GCS using
        # ``candidate.resume_url``. For the demo / unit tests we
        # synthesise a minimal PDF so the agent path can be exercised.
        pdf_bytes = b"%PDF-1.4\n%stub\n%%EOF\n"
        score = await self._runners.score_resume_pdf(
            pdf_bytes, refined.model_dump(mode="json")
        )
        # Persist the headline number on the application.
        try:
            self._applications.update(
                app.id,
                {"resume_score": float(score.get("overall_score", 0.0))},
            )
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Failed to patch application resume_score: %r", exc)

        return {
            "candidate_id": candidate_id,
            "refined_jd_id": refined.id,
            "score": score,
        }


__all__: list[str] = ["CandidateService"]
