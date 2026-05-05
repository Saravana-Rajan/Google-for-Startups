"""Repository for the ``applications`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import Application


class ApplicationRepository(BaseRepository[Application]):
    """CRUD wrapper for ``Application`` documents.

    The Coordinator agent is the principal author; every gating agent
    (MCQ, coding, interviewers, HR) writes status transitions back here.
    """

    collection_name = "applications"
    model_cls = Application

    def list_for_job(self, job_id: str, limit: int = 200) -> list[Application]:
        """Return all applications attached to a single job.

        Args:
            job_id: Foreign key into ``jobs``.
            limit: Maximum number of documents to return.

        Returns:
            List of matching applications.
        """

        return self.list(filter={"job_id": job_id}, limit=limit)


__all__: list[str] = ["ApplicationRepository"]
