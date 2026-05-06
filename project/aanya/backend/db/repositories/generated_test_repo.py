"""Repository for the ``generated_tests`` collection.

Each document caches a ready-to-serve MCQ or coding paper for a single
``Job``. The collection is keyed by ``(job_id, type)`` at the helper
layer so a job has at most one MCQ paper and one coding paper in this
collection at any time.

Routes call :meth:`GeneratedTestRepository.find_by_job_and_type` to reuse
an already-generated paper instead of re-running the LLM on every
candidate, which keeps costs predictable and the demo flow snappy.
"""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import GeneratedTest, GeneratedTestType


class GeneratedTestRepository(BaseRepository[GeneratedTest]):
    """CRUD wrapper for cached per-job MCQ / coding papers."""

    collection_name = "generated_tests"
    model_cls = GeneratedTest

    def find_by_job_and_type(
        self,
        job_id: str,
        test_type: GeneratedTestType,
    ) -> GeneratedTest | None:
        """Return the cached test for a given job + type, or ``None``.

        Args:
            job_id: Foreign key into ``jobs``.
            test_type: ``"mcq"`` or ``"coding"``.

        Returns:
            The most recently persisted matching :class:`GeneratedTest`,
            or ``None`` if none exists.
        """

        matches = self.list(
            filter={"job_id": job_id, "type": test_type},
            limit=5,
        )
        if not matches:
            return None
        # Newest wins so a force-regenerate always supersedes the
        # earlier cached entry deterministically.
        matches.sort(key=lambda m: m.generated_at, reverse=True)
        return matches[0]

    def list_for_job(self, job_id: str, limit: int = 10) -> list[GeneratedTest]:
        """Return every cached test attached to a job, newest first.

        Args:
            job_id: Foreign key into ``jobs``.
            limit: Page cap.

        Returns:
            List of cached tests, newest ``generated_at`` first.
        """

        results = self.list(filter={"job_id": job_id}, limit=limit)
        results.sort(key=lambda r: r.generated_at, reverse=True)
        return results


__all__: list[str] = ["GeneratedTestRepository"]
