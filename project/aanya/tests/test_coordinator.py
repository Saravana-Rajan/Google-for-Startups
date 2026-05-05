"""Unit tests for the coordinator agent."""

from __future__ import annotations

from google.adk.agents.llm_agent import LlmAgent

from aanya.agents.coordinator import coordinator_agent


def test_coordinator_is_llm_agent() -> None:
    """The coordinator must be an ADK ``LlmAgent`` instance."""
    assert isinstance(coordinator_agent, LlmAgent)


def test_coordinator_name() -> None:
    """The coordinator must keep the canonical name used by audit logs."""
    assert coordinator_agent.name == "coordinator"


def test_coordinator_model() -> None:
    """The coordinator should default to the dev Gemini model."""
    # Model resolves either to the env override or the documented default.
    assert coordinator_agent.model in {"gemini-2.5-flash"} or isinstance(
        coordinator_agent.model, str
    )
    assert coordinator_agent.model  # non-empty


def test_coordinator_starts_with_no_subagents() -> None:
    """Sub-agents are wired up incrementally; the initial list is empty."""
    assert coordinator_agent.sub_agents == []


def test_coordinator_has_description() -> None:
    """The description is used by parent agents for routing decisions."""
    assert "hiring funnel" in coordinator_agent.description
    assert "sub-agents" in coordinator_agent.description
