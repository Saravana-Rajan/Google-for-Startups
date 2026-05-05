"""Repository for the ``jobs`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import Job, JobStatus


class JobRepository(BaseRepository[Job]):
    """CRUD wrapper for ``Job`` documents."""

    collection_name = "jobs"
    model_cls = Job

    def list_by_status(self, status: JobStatus, limit: int = 50) -> list[Job]:
        """Convenience filter for the dashboard (open jobs panel).

        Args:
            status: Job lifecycle state to filter on.
            limit: Maximum number of documents to return.

        Returns:
            List of matching ``Job`` instances.
        """

        return self.list(filter={"status": status}, limit=limit)


__all__: list[str] = ["JobRepository"]
