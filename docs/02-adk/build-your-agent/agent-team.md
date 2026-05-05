> **Source:** https://adk.dev/tutorials/agent-team/
> **Fetched:** 2026-05-05

# Build Your First Intelligent Agent Team: A Progressive Weather Bot with ADK

## Overview

This tutorial guides developers through constructing a sophisticated multi-agent system using Google's Agent Development Kit (ADK). It demonstrates progressive complexity, starting with basic weather lookups and advancing to specialized agent teams with memory and safety mechanisms.

## Key Learning Objectives

The tutorial emphasizes mastery of five primary competencies:

- **Tool Definition & Usage**: Creating Python functions that grant agents concrete capabilities like data retrieval.
- **Multi-LLM Flexibility**: Configuring agents to leverage various leading language models (Gemini, GPT-4o, Claude Sonnet) through LiteLLM integration.
- **Agent Delegation & Collaboration**: Designing specialized sub-agents with automatic routing based on user intent.
- **Session State for Memory**: Implementing persistent state across conversational turns using `Session State` and `ToolContext`.
- **Safety Guardrails with Callbacks**: Deploying inspection and filtering mechanisms via `before_model_callback` and `before_tool_callback`.

## Prerequisites

The documentation assumes:

- "Solid understanding of Python programming"
- Familiarity with LLMs, APIs, and agent concepts
- Completion of ADK Quickstart tutorials or equivalent foundational knowledge
- Valid API keys for chosen LLM providers (Google AI Studio, OpenAI Platform, Anthropic Console)

## Step-by-Step Progression

### Step 1: Basic Weather Lookup Agent

Establishes foundational concepts through a single agent with weather retrieval capability. The tutorial emphasizes that "clear, descriptive, and accurate docstrings for your tools" are essential since LLMs rely on these to understand tool purpose, timing, and parameters.

Key components introduced:
- Tool function (`get_weather`) with mock data
- Agent configuration with model, description, and instructions
- `InMemorySessionService` for conversation management
- `Runner` orchestration engine
- Async interaction patterns

### Step 2: Multi-Model Integration with LiteLLM

Demonstrates flexible model switching without altering core application logic. The documentation shows how to wrap model identifiers in the `LiteLlm` class: `LiteLlm(model="provider/model_name")` routes requests through specified providers.

This section includes practical examples with:
- OpenAI's GPT-4o implementation
- Anthropic's Claude Sonnet configuration
- Error handling for missing or invalid API keys
- Isolated session management per agent variant

### Step 3: Agent Teams with Delegation

Introduces architectural patterns for multi-agent systems. The tutorial explains that "creating specialized sub-agents and enabling automatic routing of user requests to the most appropriate agent within a team" enhances modularity and scalability.

Implementation details:
- Greeting and farewell sub-agents for specialized tasks
- Root agent orchestration with `sub_agents` parameter
- Automatic delegation based on agent `description` fields
- Delegation flow validation through tool execution logs

### Step 4: Memory via Session State

Demonstrates persistent context management across conversational turns. The `ToolContext` object provides bridge access to session state, allowing tools to read preferences and save results during execution.

Key patterns:
- State initialization during session creation
- Reading preferences via `tool_context.state.get("key", default_value)`
- Writing to state within tool logic
- Using `output_key` parameter for automatic agent response persistence

### Steps 5-6: Safety Guardrails

Implements input and tool argument validation through callback mechanisms:

- `before_model_callback`: Inspects and potentially blocks user input before LLM processing.
- `before_tool_callback`: Validates tool arguments before execution.
- Demonstrates content filtering, query validation, and argument sanitization.

## Code Structure Notes

The documentation distinguishes between two execution contexts:

1. **Notebook Environments** (Colab, Jupyter): Use direct `await` syntax when event loops are already running.
2. **Standard Python Scripts**: Wrap async functions in `asyncio.run()` calls.

The tutorial provides example implementations for both patterns throughout.

## Configuration Elements

### Model Constants

```python
MODEL_GEMINI_2_5_FLASH = "gemini-flash-latest"
MODEL_GPT_4O = "openai/gpt-4.1"
MODEL_CLAUDE_SONNET = "claude-sonnet-4-6"
```

### Session Management

Sessions require three identifiers:
- `app_name`: Application namespace
- `user_id`: Individual user identifier
- `session_id`: Conversation session identifier

### Tool Implementation Pattern

Tool functions should:
- Include comprehensive docstrings describing purpose, arguments, and return values
- Accept `ToolContext` as final parameter for state access
- Use dictionary `.get()` methods with defaults when accessing state
- Log execution for debugging visibility

## Important Architectural Concepts

**Automatic Delegation**: Sub-agent `description` fields serve as primary routing information. The root agent's LLM interprets these descriptions to determine whether to handle requests directly or delegate to specialists.

**State Persistence**: The `output_key` parameter on agents automatically saves final textual responses to session state, enabling tracking of conversation history and previous results without explicit tool calls.

**Tool Context Integration**: Tools accessing `ToolContext` receive references to the actual session state dictionary, enabling both read operations (user preferences) and write operations (caching results, updating metadata).

## Related Resources

- ADK Python GitHub repository: https://github.com/google/adk-python
- ADK TypeScript 1.0 release
- ADK 2.0 beta with workflows: https://adk.dev/2.0/
- Multiple integration providers and deployment options
- Community contributing guidelines: https://adk.dev/community/contributing-guide/

The tutorial concludes by directing readers to alternative execution patterns through ADK's built-in tools (Web UI via `adk web`, CLI via `adk run`, API server via `adk api_server`), with equivalent code available in the `adk-docs` repository.

## Images

| Alt Text | URL |
|---|---|
| Agent Development Kit logo | https://adk.dev/assets/agent-development-kit.png |

---

> **Note:** This page is a long progressive tutorial; the WebFetch summary above captures structure and key concepts. For verbatim full code listings, refer to the original at https://adk.dev/tutorials/agent-team/.
