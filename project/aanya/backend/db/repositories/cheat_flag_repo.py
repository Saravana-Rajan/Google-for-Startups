"""Repository for the ``cheat_flags`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import CheatFlag


class CheatFlagRepository(BaseRepository[CheatFlag]):
    """CRUD wrapper for ``CheatFlag`` documents.

    The Cheat Detector emits these during MCQ and coding rounds; the
    dashboard renders them as the ``CHEATING RISK: HIGH`` chip the demo
    storyboard calls out.
    """

    collection_name = "cheat_flags"
    model_cls = CheatFlag

    def list_for_round(self, round_id: str, limit: int = 100) -> list[CheatFlag]:
        """Return every cheat flag raised against a single round.

        Args:
            round_id: Foreign key into ``rounds``.
            limit: Maximum number of documents to return.

        Returns:
            List of matching cheat flags.
        """

        return self.list(filter={"round_id": round_id}, limit=limit)


__all__: list[str] = ["CheatFlagRepository"]
