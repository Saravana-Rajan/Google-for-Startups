"""Pydantic schemas for the Asset Assigner agent.

The Asset Assigner runs after a candidate accepts the offer. It pulls
hardware (laptop / mouse / keyboard / etc.) from the Firestore inventory,
atomically marks each item as ``assigned``, and reports back what was
handed out plus the post-assignment stock count for the live dashboard.

Every field here is the wire-level contract between the orchestrator
helper, the LLM picker sub-agent, the inventory adapter, and the backend
API surface in ``backend.api.assets``. Treat field names and types as
stable.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

# Inventory categories the Asset Assigner manages -- mirrors
# ``backend.db.schema.AssetType`` so callers do not need to import the
# Firestore schema layer just to talk to this agent.
AssetTypeLiteral = Literal[
    "laptop",
    "mouse",
    "keyboard",
    "monitor",
    "headset",
    "webcam",
    "phone",
]
"""Asset categories the agent can hand out."""


class AssetRequest(BaseModel):
    """Inbound request describing the new hire who needs hardware.

    Built by the coordinator after the offer-acceptance signal fires.
    Carries enough context for the picker LLM to make a reasonable choice
    (e.g. a senior ML engineer should get a 32GB Pro-tier laptop).
    """

    candidate_id: str = Field(description="HireJays candidate id (FK).")
    candidate_name: str = Field(description="Candidate full name for the email.")
    candidate_email: EmailStr = Field(description="Candidate's verified email.")
    role_title: str = Field(
        description=(
            "Canonical role title -- influences laptop spec choice (e.g. "
            "'Senior ML Engineer' steers the picker toward 32GB+ RAM)."
        ),
    )
    seniority: Literal["fresher", "junior", "mid", "senior", "lead", "principal"] = Field(
        description="Seniority bucket; senior+ prefers higher-spec gear.",
    )
    location: str = Field(
        description="Work location (used for shipping if remote).",
    )
    requested_assets: list[AssetTypeLiteral] = Field(
        default_factory=lambda: ["laptop", "mouse", "keyboard"],
        description=(
            "Which asset categories to assign. Defaults to the standard "
            "Day-1 trio (laptop, mouse, keyboard)."
        ),
    )


class AssetAssignment(BaseModel):
    """A single hardware item handed to the candidate."""

    asset_id: str = Field(description="Firestore document id of the assigned asset.")
    asset_type: str = Field(description="Asset category (e.g. 'laptop').")
    serial_number: str = Field(description="Asset tag / serial number.")
    brand: str = Field(description="Manufacturer (e.g. 'Apple').")
    model: str = Field(description="Model name (e.g. 'MacBook Pro 14 M4').")
    assigned_at: datetime = Field(
        description="UTC timestamp at which the assignment was committed.",
    )


class AssetAssignmentResult(BaseModel):
    """Outcome of one ``assign_assets`` invocation.

    The frontend dashboard reads ``inventory_after`` to flash the live
    stock-decrement animation, and ``failed_types`` to surface 'out of
    stock' warnings to the recruiter.
    """

    request_id: str = Field(description="Generated invocation id for tracing.")
    candidate_id: str = Field(description="Echo of the request's candidate id.")
    assignments: list[AssetAssignment] = Field(
        default_factory=list,
        description="Successful assignments in request order.",
    )
    successful: bool = Field(
        description=(
            "True iff every requested asset type was assigned. Partial "
            "successes (some items out of stock) report False."
        ),
    )
    failed_types: list[str] = Field(
        default_factory=list,
        description="Asset types that could not be assigned (out of stock).",
    )
    inventory_after: dict[str, int] = Field(
        default_factory=dict,
        description=(
            "Remaining ``available`` stock by asset type after this "
            "operation, e.g. ``{'laptop': 11, 'mouse': 29, 'keyboard': 24}``. "
            "Drives the live dashboard counters."
        ),
    )
    notification_sent: bool = Field(
        default=False,
        description="True if the welcome email was dispatched.",
    )
    error_message: str | None = Field(
        default=None,
        description="Populated only when the helper hit an unrecoverable error.",
    )


class AssetPickReason(BaseModel):
    """Structured output of the LLM picker sub-agent.

    Forces the LLM to return *both* a concrete asset id and a short
    human-readable rationale, so we can audit why a particular MacBook
    Pro went to a particular new hire.
    """

    asset_id: str = Field(description="Chosen asset id (must be one of the listed candidates).")
    reasoning: str = Field(
        description="One-sentence justification for the pick (used in audit logs).",
    )


__all__: list[str] = [
    "AssetTypeLiteral",
    "AssetRequest",
    "AssetAssignment",
    "AssetAssignmentResult",
    "AssetPickReason",
]
