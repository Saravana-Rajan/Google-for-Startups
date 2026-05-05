"""Repository for the ``audit_events`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import AuditActor, AuditEvent


class AuditEventRepository(BaseRepository[AuditEvent]):
    """Append-only repository for ``AuditEvent`` documents.

    Every HireJays agent (and any human override) must write an audit event
    for state-changing actions so the funnel can be replayed end-to-end.
    """

    collection_name = "audit_events"
    model_cls = AuditEvent

    def list_for_entity(
        self,
        entity_type: str,
        entity_id: str,
        limit: int = 200,
    ) -> list[AuditEvent]:
        """Return every audit event touching a particular entity.

        Args:
            entity_type: Collection name of the affected document.
            entity_id: Document id within that collection.
            limit: Maximum number of documents to return.

        Returns:
            List of matching audit events.
        """

        return self.list(
            filter={"entity_type": entity_type, "entity_id": entity_id},
            limit=limit,
        )

    def list_for_actor(self, actor: AuditActor, limit: int = 200) -> list[AuditEvent]:
        """Return every audit event written by a specific agent.

        Args:
            actor: The actor literal (one of the 15 agents or ``human``).
            limit: Maximum number of documents to return.

        Returns:
            List of matching audit events.
        """

        return self.list(filter={"actor": actor}, limit=limit)


__all__: list[str] = ["AuditEventRepository"]
