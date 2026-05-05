"""Asset Assigner agent for HireJays.

After a candidate accepts the offer, the coordinator hands this agent
an :class:`AssetRequest`. The agent walks the requested asset types
(default: laptop + mouse + keyboard), uses an LLM picker sub-agent to
choose the *best* available item from each pool, and atomically claims
it from Firestore.

The result includes a fresh inventory snapshot so the dashboard can
flash live "stock decremented" animations during the demo. This is
the visually impressive part of the agent: every assign call really
does decrement a real (or stubbed) counter.

Two ADK agents are exposed:

* :data:`picker_agent` -- a leaf :class:`LlmAgent` with a
  ``AssetPickReason`` ``output_schema``. Invoked once per asset type
  to pick which specific instance to hand out.
* :data:`assigner_agent` -- an orchestrator-style :class:`LlmAgent`
  (no ``output_schema``) used when ADK wants to drive the assignment
  through a tool-calling agent. The Python helper
  :func:`assign_assets` is the path the coordinator actually uses.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from typing import Any, Optional

from .inventory import (
    AssetNotFoundError,
    AssetUnavailableError,
    atomic_assign,
    get_inventory_available_by_type,
    list_available,
)
from .prompts import ASSET_PICKER_SYSTEM_PROMPT
from .schemas import (
    AssetAssignment,
    AssetAssignmentResult,
    AssetPickReason,
    AssetRequest,
)

logger = logging.getLogger(__name__)

MODEL_NAME: str = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")
_APP_NAME: str = "aanya-asset-assigner"
_USER_ID: str = "aanya-system"


# ---------------------------------------------------------------------------
# ADK agent wiring (best-effort -- falls back to deterministic picker)
# ---------------------------------------------------------------------------


picker_agent: Optional[Any] = None
assigner_agent: Optional[Any] = None

try:
    from google.adk.agents import LlmAgent

    picker_agent = LlmAgent(
        name="asset_picker_agent",
        model=MODEL_NAME,
        description=(
            "Picks the single best available asset from a candidate "
            "list, scored against role / seniority / location signals."
        ),
        instruction=ASSET_PICKER_SYSTEM_PROMPT,
        output_schema=AssetPickReason,
        output_key="asset_pick",
        # Leaf agent producing structured output: ADK requires both
        # transfer flags pinned True (output_schema disables LLM-driven
        # transfer; we forbid it explicitly for safety).
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True,
    )

    # Coordinator-style agent: no output_schema, just a thin description
    # that lets ADK route ``assign_assets`` requests to it via tools.
    assigner_agent = LlmAgent(
        name="asset_assigner_agent",
        model=MODEL_NAME,
        description=(
            "Provisions Day-1 hardware (laptop, mouse, keyboard, ...) "
            "for a new hire by claiming items from the Firestore "
            "inventory and returning a live stock snapshot."
        ),
        instruction=(
            "You are the Asset Assigner. When asked to provision gear "
            "for a new hire, call the assign_assets helper with the "
            "supplied AssetRequest and return its AssetAssignmentResult "
            "verbatim. Do not invent assignments."
        ),
    )
except ImportError as exc:  # pragma: no cover - depends on install
    logger.warning(
        "google-adk not importable (%s); picker_agent unavailable. "
        "assign_assets() will use the deterministic fallback picker.",
        exc,
    )


# ---------------------------------------------------------------------------
# Deterministic picker fallback
# ---------------------------------------------------------------------------


_HIGH_SPEC_KEYWORDS: tuple[str, ...] = (
    "Pro", "Elite", "Max", "Ultra", "32GB", "64GB",
)
_ML_ROLE_KEYWORDS: tuple[str, ...] = (
    "ml", "ai", "data science", "research", "computer vision",
)
_HIGH_RAM_KEYWORDS: tuple[str, ...] = (
    "32GB", "64GB", "M4 Max", "M3 Max", "Pro 16",
)
_WIRELESS_KEYWORDS: tuple[str, ...] = ("Wireless", "MX", "Magic")


def _is_high_spec(model: str) -> bool:
    """True iff a model name suggests a higher-spec / premium tier."""

    return any(token.lower() in model.lower() for token in _HIGH_SPEC_KEYWORDS)


def _is_high_ram(model: str, notes: str) -> bool:
    """True iff a laptop's metadata indicates >=32GB RAM."""

    haystack = f"{model} {notes}".lower()
    return any(token.lower() in haystack for token in _HIGH_RAM_KEYWORDS)


def _is_wireless(model: str) -> bool:
    """True iff a peripheral's model suggests it is wireless."""

    return any(token.lower() in model.lower() for token in _WIRELESS_KEYWORDS)


def _is_ml_role(role_title: str) -> bool:
    """True iff a role title looks like ML/AI/Research."""

    title = role_title.lower()
    return any(token in title for token in _ML_ROLE_KEYWORDS)


def _serial_sort_key(serial: str) -> tuple[int, int, str]:
    """Sort key that prioritises newest year, then lowest suffix.

    A serial like ``LPT-2025-007`` parses to ``(-2025, 7, raw)`` so a
    descending year sort surfaces the newest items first; ties break on
    the numeric suffix (lower wins).
    """

    parts = serial.split("-")
    year = 0
    suffix = 0
    if len(parts) >= 3:
        try:
            year = int(parts[-2])
        except ValueError:
            year = 0
        try:
            suffix = int(parts[-1])
        except ValueError:
            suffix = 0
    return (-year, suffix, serial)


def _fallback_pick(
    candidates: list[dict[str, Any]],
    req: AssetRequest,
    asset_type: str,
) -> AssetPickReason:
    """Deterministic picker used when the LLM is unavailable.

    Implements the same selection rules as the LLM prompt so the offline
    demo path produces sensible-looking justifications.
    """

    if not candidates:
        raise ValueError("no candidates supplied to fallback picker.")

    pool = list(candidates)

    # Rule 3: ML/AI roles + laptop -> prefer high-RAM models.
    if asset_type == "laptop" and _is_ml_role(req.role_title):
        ml_pool = [c for c in pool if _is_high_ram(c.get("model", ""), c.get("notes", ""))]
        if ml_pool:
            pool = ml_pool

    # Rule 2: senior+ candidates -> prefer Pro / Elite tier when available.
    if req.seniority in ("senior", "lead", "principal"):
        senior_pool = [c for c in pool if _is_high_spec(c.get("model", ""))]
        if senior_pool:
            pool = senior_pool

    # Rule 4: peripheral + non-HQ location -> prefer wireless.
    if asset_type in ("mouse", "keyboard"):
        wireless_pool = [c for c in pool if _is_wireless(c.get("model", ""))]
        if wireless_pool:
            pool = wireless_pool

    # Rule 1: newest first (serial number suffix proxy for recency).
    pool.sort(key=lambda c: _serial_sort_key(c.get("serial_number", "")))

    chosen = pool[0]
    reason = (
        f"Fallback rule: chose {chosen.get('brand', '')} "
        f"{chosen.get('model', '')} ({chosen.get('serial_number', '')}) "
        f"for {req.seniority} {asset_type}."
    )
    return AssetPickReason(asset_id=chosen["id"], reasoning=reason[:160])


# ---------------------------------------------------------------------------
# LLM picker invocation
# ---------------------------------------------------------------------------


async def _llm_pick(
    candidates: list[dict[str, Any]],
    req: AssetRequest,
    asset_type: str,
) -> AssetPickReason:
    """Run the picker LLM, falling back to the deterministic picker on failure.

    The LLM call is best-effort: if ADK is missing, the model is
    unavailable, the response cannot be parsed as
    :class:`AssetPickReason`, or the LLM hallucinates an asset id that
    is not in ``candidates``, we transparently use :func:`_fallback_pick`.
    """

    if not candidates:
        raise ValueError("no candidates supplied to picker.")

    if picker_agent is None or os.getenv("AANYA_ASSETS_FORCE_STUB") == "1":
        return _fallback_pick(candidates, req, asset_type)

    try:  # pragma: no cover - depends on live model
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai import types

        session_service = InMemorySessionService()
        session = await session_service.create_session(
            app_name=_APP_NAME,
            user_id=_USER_ID,
        )
        runner = Runner(
            app_name=_APP_NAME,
            agent=picker_agent,
            session_service=session_service,
        )
        payload = {
            "asset_type": asset_type,
            "candidate": req.model_dump(mode="json"),
            "available_assets": candidates,
        }
        user_text = (
            "Pick the single best available asset for this new hire. "
            "Respond with one AssetPickReason JSON object whose asset_id "
            "matches one of the available_assets[*].id values exactly.\n\n"
            + json.dumps(payload, indent=2, default=str)
        )
        new_message = types.Content(role="user", parts=[types.Part(text=user_text)])

        final_text: str | None = None
        async for event in runner.run_async(
            user_id=_USER_ID,
            session_id=session.id,
            new_message=new_message,
        ):
            if event.is_final_response() and event.content and event.content.parts:
                final_text = "".join(
                    part.text
                    for part in event.content.parts
                    if part.text and not getattr(part, "thought", False)
                )
        if not final_text:
            logger.warning("picker_agent produced no final text; using fallback.")
            return _fallback_pick(candidates, req, asset_type)
        pick = AssetPickReason.model_validate_json(final_text)
        valid_ids = {c["id"] for c in candidates}
        if pick.asset_id not in valid_ids:
            logger.warning(
                "picker_agent hallucinated id %s (not in pool); using fallback.",
                pick.asset_id,
            )
            return _fallback_pick(candidates, req, asset_type)
        return pick
    except Exception as exc:  # noqa: BLE001 - best-effort picker
        logger.warning("LLM picker failed (%r); using fallback.", exc)
        return _fallback_pick(candidates, req, asset_type)


# ---------------------------------------------------------------------------
# Orchestrator helper
# ---------------------------------------------------------------------------


async def _trigger_notification(
    req: AssetRequest, assignments: list[AssetAssignment]
) -> bool:
    """Best-effort: ping the auto_notifier with an asset-assigned context.

    The auto_notifier's ``decision`` Literal does not currently include
    ``asset_assigned``; we attempt that value first and fall back to
    ``joining_confirmed`` (the Day-1 welcome template) if validation
    rejects it. Returns ``True`` iff the notifier accepted the send.
    """

    try:
        from agents.auto_notifier import NotificationContext, notify
    except Exception as exc:  # pragma: no cover - optional dep
        logger.debug("auto_notifier unavailable (%s); skipping notification.", exc)
        return False

    extra_context: dict[str, Any] = {
        "assignments": [a.model_dump(mode="json") for a in assignments],
        "asset_event": "asset_assigned",
    }
    base_kwargs: dict[str, Any] = {
        "candidate_id": req.candidate_id,
        "candidate_name": req.candidate_name,
        "candidate_email": req.candidate_email,
        "job_id": req.candidate_id,  # asset assignment is post-hire; reuse cand id.
        "job_title": req.role_title,
        "extra_context": extra_context,
    }

    context: Any
    try:
        context = NotificationContext(decision="asset_assigned", **base_kwargs)  # type: ignore[arg-type]
    except Exception:
        # Schema does not (yet) accept "asset_assigned"; fall back to the
        # Day-1 welcome decision so we still ship a real email.
        context = NotificationContext(decision="joining_confirmed", **base_kwargs)

    try:
        _, result = await notify(context, send=True, personalize=False)
        return bool(result.sent)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("auto_notifier.notify failed (%r); marking unsent.", exc)
        return False


async def assign_assets(req: AssetRequest) -> AssetAssignmentResult:
    """Assign every requested asset type to the candidate.

    Walks ``req.requested_assets`` in order and, per type:
      1. Lists ``available`` items in Firestore (or the stub store).
      2. Skips the type and records it in ``failed_types`` if empty.
      3. Asks the picker LLM (or the deterministic fallback) for the
         best item.
      4. Calls :func:`inventory.atomic_assign` to claim it. On a race
         (item became unavailable between list and claim), retries up
         to three times by re-listing and re-picking.
      5. Records the assignment.

    After the walk, captures a fresh inventory summary, fires the
    Auto-Notifier (best effort), and returns the
    :class:`AssetAssignmentResult`.

    Args:
        req: Inbound :class:`AssetRequest` from the coordinator.

    Returns:
        A populated :class:`AssetAssignmentResult` describing what was
        assigned, what failed, and the resulting stock counts.
    """

    request_id = f"asset-{uuid.uuid4()}"
    logger.info(
        "Asset assignment %s starting for candidate=%s role=%s types=%s",
        request_id,
        req.candidate_id,
        req.role_title,
        req.requested_assets,
    )

    assignments: list[AssetAssignment] = []
    failed_types: list[str] = []
    error_message: str | None = None

    try:
        for asset_type in req.requested_assets:
            assigned = await _assign_one_type(req, asset_type)
            if assigned is None:
                failed_types.append(asset_type)
                logger.info(
                    "Out of stock for type=%s (request=%s)", asset_type, request_id
                )
            else:
                assignments.append(assigned)
                logger.info(
                    "Assigned %s (%s) to candidate=%s",
                    assigned.asset_id,
                    assigned.serial_number,
                    req.candidate_id,
                )
    except Exception as exc:  # noqa: BLE001 - capture and surface to caller
        logger.exception("assign_assets failed for request=%s", request_id)
        error_message = str(exc)

    inventory_after = await get_inventory_available_by_type()

    notification_sent = False
    if assignments:
        notification_sent = await _trigger_notification(req, assignments)

    successful = bool(assignments) and not failed_types and error_message is None
    return AssetAssignmentResult(
        request_id=request_id,
        candidate_id=req.candidate_id,
        assignments=assignments,
        successful=successful,
        failed_types=failed_types,
        inventory_after=inventory_after,
        notification_sent=notification_sent,
        error_message=error_message,
    )


async def _assign_one_type(
    req: AssetRequest, asset_type: str, *, max_retries: int = 3
) -> AssetAssignment | None:
    """Pick + claim a single asset of ``asset_type``.

    Returns ``None`` if no items of that type are available. Retries up
    to ``max_retries`` times on a race condition (asset became
    unavailable between the list and the claim).
    """

    for attempt in range(max_retries):
        candidates = await list_available(asset_type)
        if not candidates:
            return None
        pick = await _llm_pick(candidates, req, asset_type)
        try:
            claimed = await atomic_assign(pick.asset_id, req.candidate_id)
        except AssetUnavailableError as exc:
            logger.info(
                "Race on asset=%s (attempt=%d/%d): %s",
                pick.asset_id,
                attempt + 1,
                max_retries,
                exc,
            )
            continue
        except AssetNotFoundError as exc:
            logger.warning(
                "Picker chose missing asset=%s: %s; retrying.",
                pick.asset_id,
                exc,
            )
            continue
        return AssetAssignment(
            asset_id=str(claimed["id"]),
            asset_type=str(claimed.get("type", asset_type)),
            serial_number=str(claimed.get("serial_number", "")),
            brand=str(claimed.get("brand", "")),
            model=str(claimed.get("model", "")),
            assigned_at=_coerce_assigned_at(claimed.get("assigned_at")),
        )
    logger.warning("Exhausted %d retries assigning type=%s.", max_retries, asset_type)
    return None


def _coerce_assigned_at(value: Any) -> Any:
    """Normalise ``assigned_at`` from Firestore / stub into a datetime.

    Firestore returns native datetimes; the stub returns ISO strings
    when round-tripped through ``to_public()``. Pydantic v2 accepts
    both via constructor coercion, so we mostly hand off the raw value.
    The exception is ``None`` -- the schema field is required, so we
    fill in "now" rather than blow up the assignment record.
    """

    from datetime import datetime, timezone

    if value is None:
        return datetime.now(tz=timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return datetime.now(tz=timezone.utc)
    return value


# ---------------------------------------------------------------------------
# ADK tool wrapper
# ---------------------------------------------------------------------------


async def assign_assets_tool(request_json: str) -> str:
    """ADK tool wrapper around :func:`assign_assets`.

    Args:
        request_json: JSON-encoded :class:`AssetRequest`.

    Returns:
        JSON-encoded :class:`AssetAssignmentResult` (or an error envelope).
    """

    try:
        req = AssetRequest.model_validate_json(request_json)
    except Exception as exc:  # noqa: BLE001 - convert to JSON error envelope
        return json.dumps({"error": f"invalid asset request: {exc}"})

    try:
        result = await assign_assets(req)
    except Exception as exc:  # noqa: BLE001 - convert to JSON error envelope
        return json.dumps({"error": str(exc)})

    return result.model_dump_json()


__all__ = [
    "MODEL_NAME",
    "AssetAssignment",
    "AssetAssignmentResult",
    "AssetPickReason",
    "AssetRequest",
    "assign_assets",
    "assign_assets_tool",
    "assigner_agent",
    "picker_agent",
]
