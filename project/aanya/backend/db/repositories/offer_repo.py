"""Repository for the ``offers`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import Offer


class OfferRepository(BaseRepository[Offer]):
    """CRUD wrapper for ``Offer`` documents.

    Written by the Offer Generator; ``status`` is patched as the candidate
    progresses through e-sign (``sent`` -> ``viewed`` -> ``accepted``).
    """

    collection_name = "offers"
    model_cls = Offer

    def get_for_application(self, application_id: str) -> Offer | None:
        """Return the (single) Offer attached to an Application, if any.

        Args:
            application_id: Foreign key into ``applications``.

        Returns:
            The matching Offer, or ``None`` if no offer has been created.
        """

        matches = self.list(filter={"application_id": application_id}, limit=1)
        return matches[0] if matches else None


__all__: list[str] = ["OfferRepository"]
