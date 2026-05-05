"""Job orchestration service.

Encapsulates the multi-step pipeline triggered when a recruiter posts a
new job: refine the brief into a structured ``RefinedJD``, persist it,
create the parent ``Job`` document, and (optionally) fan out the
Sourcer in a background task.

Routes in ``backend.api.jobs`` delegate to this module so the same
behaviour is reachable from unit tests without spinning up FastAPI.
"""

from __future__ import annotations

import logging
from typing import Any

from backend.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    JobRepository,
    RefinedJDRepository,
)
from backend.db.schema import Candidate, Job, RefinedJD

logger = logging.getLogger(__name__)


class JobService:
    """Coordinates the JD Refiner / Sourcer / persistence pipeline."""

    def __init__(
        self,
        job_repo: JobRepository,
        refined_jd_repo: RefinedJDRepository,
        candidate_repo: CandidateRepository,
        application_repo: ApplicationRepository,
        runners: Any,
    ) -> None:
        """Bind repositories and the agent-runner namespace.

        Args:
            job_repo: ``Job`` repository.
            refined_jd_repo: ``RefinedJD`` repository.
            candidate_repo: ``Candidate`` repository (for sourcer writes).
            application_repo: ``Application`` repository (for sourcer writes).
            runners: The ``backend.api.agent_runners`` module (or any
                duck-typed substitute) exposing the ``refine_jd`` /
                ``run_sourcer`` coroutines.
        """

        self._jobs = job_repo
        self._jds = refined_jd_repo
        self._candidates = candidate_repo
        self._applications = application_repo
        self._runners = runners

    async def create_job(self, intake: dict[str, Any]) -> dict[str, Any]:
        """Run the recruiter intake -> RefinedJD -> Job pipeline.

        Args:
            intake: ``JobIntakeRequest`` payload as a dict.

        Returns:
            Dict with ``job_id``, ``refined_jd_id`` and ``status``.
        """

        refined_payload = await self._runners.refine_jd(intake)
        refined_model = RefinedJD.model_validate(refined_payload)
        refined_jd_id = self._jds.create(refined_model)
        logger.info("Persisted RefinedJD id=%s", refined_jd_id)

        job_model = Job(
            title=refined_payload["title"],
            refined_jd_id=refined_jd_id,
            recruiter_id=intake.get("recruiter_id", "recruiter-default"),
            hiring_manager_id=intake.get("hiring_manager_id", "hm-default"),
            status="open",
            salary_min_lpa=float(intake.get("salary_min_lpa", 0.0)),
            salary_max_lpa=float(intake.get("salary_max_lpa", 0.0)),
            location=intake.get("location", refined_payload["location"]),
            openings_count=int(intake.get("openings_count", 1)),
        )
        job_id = self._jobs.create(job_model)
        logger.info("Persisted Job id=%s", job_id)

        return {
            "job_id": job_id,
            "refined_jd_id": refined_jd_id,
            "status": "open",
        }

    async def run_sourcer_for_job(self, job_id: str, refined_jd_id: str) -> int:
        """Background helper — fans out the Sourcer and persists candidates.

        Args:
            job_id: Job to attach sourced candidates to.
            refined_jd_id: RefinedJD that drives the Sourcer.

        Returns:
            Number of candidates persisted.
        """

        refined_jd = self._jds.get_by_id(refined_jd_id)
        if refined_jd is None:
            logger.warning("Sourcer skipped — RefinedJD %s missing.", refined_jd_id)
            return 0

        sourced = await self._runners.run_sourcer(refined_jd.model_dump(mode="json"))
        persisted = 0
        for c in sourced:
            try:
                existing = self._candidates.find_by_email(c["email"])
                if existing is not None:
                    candidate_id = existing.id
                else:
                    candidate = Candidate.model_validate(c)
                    candidate_id = self._candidates.create(candidate)
                # Best-effort: link to the job by creating an Application.
                self._applications.create(
                    self._applications.model_cls(
                        job_id=job_id,
                        candidate_id=candidate_id,
                        status="new",
                    )
                )
                persisted += 1
            except Exception as exc:  # pragma: no cover - defensive
                logger.warning("Failed to persist sourced candidate: %r", exc)
        logger.info(
            "Sourcer persisted %d/%d candidates for job=%s",
            persisted,
            len(sourced),
            job_id,
        )
        return persisted

    def list_jobs(self, status: str | None = None, limit: int = 50) -> list[Job]:
        """Return jobs filtered by optional status.

        Args:
            status: Optional ``JobStatus`` literal.
            limit: Page cap.

        Returns:
            List of ``Job`` documents.
        """

        if status:
            return self._jobs.list_by_status(status, limit=limit)  # type: ignore[arg-type]
        return self._jobs.list(limit=limit)

    def get_job_detail(self, job_id: str) -> dict[str, Any] | None:
        """Return a job + its RefinedJD + candidate count.

        Args:
            job_id: Firestore id.

        Returns:
            ``{"job", "refined_jd", "candidate_count"}`` or ``None``.
        """

        job = self._jobs.get_by_id(job_id)
        if job is None:
            return None
        refined = self._jds.get_by_id(job.refined_jd_id)
        applications = self._applications.list_for_job(job_id, limit=500)
        return {
            "job": job,
            "refined_jd": refined,
            "candidate_count": len(applications),
        }

    def update_status(self, job_id: str, status: str) -> Job | None:
        """Patch the status of a job.

        Args:
            job_id: Firestore id.
            status: New status literal.

        Returns:
            The refreshed job, or ``None`` if no such job exists.
        """

        if self._jobs.get_by_id(job_id) is None:
            return None
        self._jobs.update(job_id, {"status": status})
        return self._jobs.get_by_id(job_id)


__all__: list[str] = ["JobService"]
