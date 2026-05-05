"""Repository for the ``candidates`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import Candidate


class CandidateRepository(BaseRepository[Candidate]):
    """CRUD wrapper for ``Candidate`` documents.

    Written primarily by the Multi-Source Sourcer; updated by the
    Resume Scorer, interviewers, and the Coordinator.
    """

    collection_name = "candidates"
    model_cls = Candidate

    def find_by_email(self, email: str) -> Candidate | None:
        """Look up a candidate by email (uniqueness is repo-enforced).

        Args:
            email: Candidate email to search for.

        Returns:
            The first matching candidate, or ``None`` if no match.
        """

        matches = self.list(filter={"email": email}, limit=1)
        return matches[0] if matches else None


__all__: list[str] = ["CandidateRepository"]
