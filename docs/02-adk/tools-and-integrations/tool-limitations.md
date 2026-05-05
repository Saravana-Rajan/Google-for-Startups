> **Source:** https://adk.dev/tools/limitations/
> **Fetched:** 2026-05-05

# Tool Limitations - Agent Development Kit (ADK)

## Overview

The ADK documentation page on tool limitations outlines constraints when using specific built-in tools within agent workflows.

## Key Limitation: One Tool Per Agent

The primary constraint affects certain ADK tools in specific versions:

> "use of specific tools within an agent excludes the use of any other tools in that agent"

This applies to:
- Code Execution with Gemini API
- Google Search with Gemini API
- Agent Search

**Version Note:** This limitation only affects "ADK Python v1.15.0 and lower" for search tools. Newer versions include built-in workarounds.

## Two Recommended Workarounds

**Workaround #1 - AgentTool.create():** Users can wrap constraint-bound tools in separate agents and compose them using the `AgentTool` method, creating a multi-agent hierarchy to bypass the restriction.

**Workaround #2 - bypass_multi_tools_limit:** ADK Python offers a direct parameter (`bypass_multi_tools_limit=True`) for `GoogleSearchTool` and `VertexAiSearchTool` that eliminates the limitation.

## Additional Constraint

The documentation warns that "built-in tools cannot be used within a sub-agent" except for `GoogleSearchTool` and `VertexAiSearchTool` in ADK Python with the workaround enabled.

**Source:** https://adk.dev/tools/limitations/
