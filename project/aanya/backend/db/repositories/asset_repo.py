"""Repository for the ``assets`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import Asset, AssetType


class AssetRepository(BaseRepository[Asset]):
    """CRUD wrapper for ``Asset`` (laptop, mouse, etc.) documents.

    The Asset Assigner agent reads ``status='available'`` items, picks
    one, then patches it to ``status='assigned'`` with the candidate id.
    """

    collection_name = "assets"
    model_cls = Asset

    def list_available(self, asset_type: AssetType, limit: int = 25) -> list[Asset]:
        """List free inventory of a particular type.

        Args:
            asset_type: Inventory category (e.g. ``"laptop"``).
            limit: Maximum number of documents to return.

        Returns:
            List of available assets of the requested type.
        """

        return self.list(
            filter={"type": asset_type, "status": "available"},
            limit=limit,
        )


__all__: list[str] = ["AssetRepository"]
