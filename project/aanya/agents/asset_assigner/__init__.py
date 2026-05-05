"""Asset Assigner agent package.

After a candidate accepts the offer, the coordinator hands this agent
an :class:`AssetRequest`. The agent picks one item from the Firestore
inventory for each requested asset type (laptop / mouse / keyboard /
...), atomically claims it for the new hire, and returns a fresh
inventory snapshot that the dashboard uses to flash the live "stock
decremented" animation during the demo.

Public surface:

* :func:`assign_assets`           -- the orchestrator the coordinator
  calls.
* :data:`picker_agent`            -- the leaf ``LlmAgent`` that picks
  WHICH specific asset to assign (one invocation per asset type). May
  be ``None`` if google-adk is missing.
* :data:`assigner_agent`          -- the orchestrator-style ``LlmAgent``
  ADK can route to via tools. May be ``None`` if google-adk is missing.
* :func:`assign_assets_tool`      -- thin JSON-in / JSON-out wrapper
  for ADK-tool-driven flows.
* :func:`list_available`,
  :func:`atomic_assign`,
  :func:`get_inventory_summary`,
  :func:`get_inventory_available_by_type`,
  :func:`reset_stub_inventory`,
  :func:`stub_inventory_size`     -- inventory primitives (Firestore
  with in-memory stub-mode fallback). Useful for tests and direct
  callers.
* :data:`STUB_INVENTORY_SIZE`     -- total items pre-loaded into the
  stub store for the offline demo.
* :class:`AssetRequest`,
  :class:`AssetAssignment`,
  :class:`AssetAssignmentResult`,
  :class:`AssetPickReason`        -- the schema contracts.
* :class:`AssetUnavailableError`,
  :class:`AssetNotFoundError`     -- the inventory exception types.
"""

from .agent import (
    MODEL_NAME,
    assign_assets,
    assign_assets_tool,
    assigner_agent,
    picker_agent,
)
from .inventory import (
    AssetNotFoundError,
    AssetUnavailableError,
    STUB_INVENTORY_SIZE,
    atomic_assign,
    get_inventory_available_by_type,
    get_inventory_summary,
    list_available,
    reset_stub_inventory,
    stub_inventory_size,
)
from .prompts import ASSET_PICKER_SYSTEM_PROMPT
from .schemas import (
    AssetAssignment,
    AssetAssignmentResult,
    AssetPickReason,
    AssetRequest,
    AssetTypeLiteral,
)

__all__ = [
    "ASSET_PICKER_SYSTEM_PROMPT",
    "AssetAssignment",
    "AssetAssignmentResult",
    "AssetNotFoundError",
    "AssetPickReason",
    "AssetRequest",
    "AssetTypeLiteral",
    "AssetUnavailableError",
    "MODEL_NAME",
    "STUB_INVENTORY_SIZE",
    "assign_assets",
    "assign_assets_tool",
    "assigner_agent",
    "atomic_assign",
    "get_inventory_available_by_type",
    "get_inventory_summary",
    "list_available",
    "picker_agent",
    "reset_stub_inventory",
    "stub_inventory_size",
]
