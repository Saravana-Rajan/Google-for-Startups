"""Repository for the ``rounds`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import Round


class RoundRepository(BaseRepository[Round]):
    """CRUD wrapper for ``Round`` documents.

    Each interview round (MCQ, coding, tech1, tech2, HR) lives here so
    cheat flags, raw responses, and per-round scores can be queried
    independently from the parent Application.
    """

    collection_name = "rounds"
    model_cls = Round

    def list_for_application(self, application_id: str, limit: int = 10) -> list[Round]:
        """Return all rounds attached to an application, oldest first.

        Args:
            application_id: Foreign key into ``applications``.
            limit: Maximum number of documents to return (defaults to 10
                because a single application has at most 5 rounds).

        Returns:
            List of matching rounds.
        """

        return self.list(filter={"application_id": application_id}, limit=limit)


__all__: list[str] = ["RoundRepository"]
