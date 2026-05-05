"""Repository for the ``documents`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import Document


class DocumentRepository(BaseRepository[Document]):
    """CRUD wrapper for KYC / onboarding ``Document`` records.

    Written by the candidate upload UI; verified-then-patched by the
    Document Verifier + Day-1 Briefer agent.
    """

    collection_name = "documents"
    model_cls = Document

    def list_for_candidate(self, candidate_id: str, limit: int = 50) -> list[Document]:
        """Return every document uploaded by a single candidate.

        Args:
            candidate_id: Foreign key into ``candidates``.
            limit: Maximum number of documents to return.

        Returns:
            List of matching documents.
        """

        return self.list(filter={"candidate_id": candidate_id}, limit=limit)


__all__: list[str] = ["DocumentRepository"]
