"""Generic base repository — DRYs up CRUD across every collection.

Each concrete repository (``JobRepository``, ``CandidateRepository``,
etc.) inherits from :class:`BaseRepository` and supplies two class-level
attributes:

    * ``collection_name``: Firestore collection path.
    * ``model_cls``: Pydantic model used to (de)serialise documents.

The base class then provides ``create``, ``get_by_id``, ``list``,
``update`` and ``delete`` with consistent semantics:

    * Timestamps are managed automatically (``created_at`` on insert,
      ``updated_at`` on every write).
    * Pydantic validation runs on every read **and** write so corrupt
      documents fail loudly in the agent rather than silently somewhere
      downstream.
    * The Firestore client is injected at construction time; no module
      ever calls :func:`backend.db.firestore_client.get_db` from inside
      a repository, which keeps unit tests trivial.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, ClassVar, Generic, TypeVar

from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)


class BaseRepository(Generic[ModelT]):
    """Generic CRUD wrapper around a single Firestore collection.

    Subclasses declare ``collection_name`` and ``model_cls`` and inherit
    the full CRUD surface. Subclasses may add collection-specific helpers
    (e.g. ``CandidateRepository.find_by_email``) but should not override
    the inherited methods.
    """

    collection_name: ClassVar[str] = ""
    model_cls: ClassVar[type[BaseModel]] = BaseModel

    def __init__(self, db: Any) -> None:
        """Bind the repo to a Firestore client.

        Args:
            db: A ``google.cloud.firestore.Client`` instance (or a stub
                that quacks like one — used by unit tests).
        """

        if not self.collection_name:
            raise RuntimeError(
                f"{type(self).__name__} must declare a non-empty collection_name."
            )
        self._db = db
        self._collection = db.collection(self.collection_name)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _utc_now() -> datetime:
        """Return current UTC datetime (factored out for monkey-patching).

        Returns:
            Timezone-aware UTC datetime.
        """

        return datetime.now(tz=timezone.utc)

    def _to_doc(self, model: ModelT) -> dict[str, Any]:
        """Serialise a Pydantic model into a Firestore-friendly dict.

        ``mode='json'`` coerces ``datetime``/``date`` and ``HttpUrl``
        into JSON-safe primitives so the Firestore client never has to
        wrestle with custom Python types.

        Args:
            model: Pydantic model instance.

        Returns:
            Dict suitable for ``DocumentReference.set``.
        """

        # ``id`` lives in the doc reference, not the document body, so
        # we strip it before persisting to avoid storing it twice.
        payload = model.model_dump(mode="json", exclude={"id"})
        return payload

    def _from_doc(self, doc_id: str, data: dict[str, Any]) -> ModelT:
        """Inflate a Firestore snapshot into a validated Pydantic model.

        Args:
            doc_id: Firestore document id.
            data: Raw document payload returned by the SDK.

        Returns:
            A populated ``model_cls`` instance.
        """

        merged = {**data, "id": doc_id}
        return self.model_cls.model_validate(merged)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Public CRUD surface
    # ------------------------------------------------------------------

    def create(self, model: ModelT) -> str:
        """Persist a new document and return its generated id.

        ``created_at`` and ``updated_at`` are stamped server-side (well —
        client-side, but in UTC, the moment we hit the wire).

        Args:
            model: Validated Pydantic instance to persist.

        Returns:
            The Firestore-generated document id.
        """

        now = self._utc_now()
        # ``model_copy`` keeps the input immutable for the caller.
        stamped = model.model_copy(update={"created_at": now, "updated_at": now})
        payload = self._to_doc(stamped)

        # ``add`` returns ``(write_result, doc_ref)`` in the firestore SDK.
        _, doc_ref = self._collection.add(payload)
        return doc_ref.id

    def get_by_id(self, doc_id: str) -> ModelT | None:
        """Fetch a single document by id.

        Args:
            doc_id: Firestore document id.

        Returns:
            The validated model, or ``None`` if no such document exists.
        """

        snapshot = self._collection.document(doc_id).get()
        if not snapshot.exists:
            return None
        return self._from_doc(snapshot.id, snapshot.to_dict() or {})

    def list(self, filter: dict[str, Any] | None = None, limit: int = 50) -> list[ModelT]:
        """List documents matching equality filters.

        Args:
            filter: Mapping of ``field -> value`` for equality matches.
                Pass ``None`` (the default) to list everything (capped
                by ``limit``). Range / array-contains queries are out
                of scope and should be added by the concrete subclass.
            limit: Maximum number of documents to return.

        Returns:
            List of validated models.
        """

        query: Any = self._collection
        for field, value in (filter or {}).items():
            query = query.where(field, "==", value)
        query = query.limit(limit)

        results: list[ModelT] = []
        for snap in query.stream():
            results.append(self._from_doc(snap.id, snap.to_dict() or {}))
        return results

    def update(self, doc_id: str, partial: dict[str, Any]) -> None:
        """Patch a subset of fields on an existing document.

        ``updated_at`` is always refreshed; callers cannot suppress it.

        Args:
            doc_id: Firestore document id.
            partial: Fields to overwrite. Validation against the model
                schema is delegated to Firestore + the next read — partial
                writes are by definition not full-model-valid.
        """

        merged = {**partial, "updated_at": self._utc_now().isoformat()}
        self._collection.document(doc_id).update(merged)

    def delete(self, doc_id: str) -> None:
        """Hard-delete a document.

        Args:
            doc_id: Firestore document id.
        """

        self._collection.document(doc_id).delete()


__all__: list[str] = ["BaseRepository", "ModelT"]
