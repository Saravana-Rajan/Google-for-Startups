# google/adk-python — Reference Repo Notes

> **Source:** `https://github.com/google/adk-python`
> **Fetched:** 2026-05-05
> **Local clone:** `references/adk-python/` (shallow, depth=1)

## Tagline

> An open-source, **code-first Python framework** for building, evaluating, and deploying sophisticated AI agents with flexibility and control.

## Important links from the README

- Docs — https://google.github.io/adk-docs/
- Samples — https://github.com/google/adk-samples
- Java ADK — https://github.com/google/adk-java
- Go ADK — https://github.com/google/adk-go
- ADK Web (dev UI) — https://github.com/google/adk-web
- PyPI — https://pypi.org/project/google-adk/
- Reddit — https://www.reddit.com/r/agentdevelopmentkit/

## What's new (as of capture)

- **Custom Service Registration** — register custom service implementations in the FastAPI server.
- **Rewind** — rewind a session to before a previous invocation.
- **New CodeExecutor** — `AgentEngineSandboxCodeExecutor` runs agent-generated code via Vertex AI Code Execution Sandbox API.

## Key features (per README)

- **Rich Tool Ecosystem** — pre-built tools, custom functions, OpenAPI specs, **MCP tools**, integrate existing tools.
- **Code-First Development** — agent logic, tools, and orchestration in Python.
- **Agent Config** — build agents without code (declarative); see https://google.github.io/adk-docs/agents/config/
- **Tool Confirmation (HITL)** — guard tool execution with explicit confirmation.
- **Modular Multi-Agent Systems** — compose specialized agents into hierarchies.
- **Deploy Anywhere** — Cloud Run or Vertex AI Agent Engine.

## Installation

```bash
# Stable (recommended) — bi-weekly cadence
pip install google-adk

# With optional integrations
pip install "google-adk[extensions]"

# Dev (latest main branch)
pip install git+https://github.com/google/adk-python.git@main
```

## Single-agent example (from README)

```python
from google.adk.agents import Agent
from google.adk.tools import google_search

root_agent = Agent(
    name="search_assistant",
    model="gemini-2.5-flash",
    instruction="You are a helpful assistant. Answer user questions using Google Search when needed.",
    description="An assistant that can search the web.",
    tools=[google_search]
)
```

## Multi-agent example (from README)

```python
from google.adk.agents import LlmAgent, BaseAgent

greeter = LlmAgent(name="greeter", model="gemini-2.5-flash", ...)
task_executor = LlmAgent(name="task_executor", model="gemini-2.5-flash", ...)

coordinator = LlmAgent(
    name="Coordinator",
    model="gemini-2.5-flash",
    description="I coordinate greetings and tasks.",
    sub_agents=[greeter, task_executor]
)
```

## A2A (Agent-to-Agent) protocol

ADK integrates with the A2A protocol — see https://github.com/google-a2a/A2A/ and the example at https://github.com/a2aproject/a2a-samples/tree/main/samples/python/agents.

## Evaluation

```bash
adk eval \
    samples_for_testing/hello_world \
    samples_for_testing/hello_world/hello_world_eval_set_001.evalset.json
```

## Vibe coding

The repo provides:
- `llms.txt` — summarized LLM context
- `llms-full.txt` — full LLM context

Useful when building agents *with* an LLM coding assistant.

## Repo top-level layout (from clone)

```
adk-python/
├── .gemini/                # Gemini configuration
├── .github/                # GitHub workflows + templates
├── assets/                 # README images
├── contributing/
├── scripts/
├── src/google/adk/         # Main source — primary reading material
├── tests/
├── AGENTS.md
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE                 # Apache-2.0
├── README.md
├── llms.txt                # Summarized context for LLMs
├── llms-full.txt           # Full context for LLMs
├── pylintrc
└── pyproject.toml
```

## Notes for our Track 1 build

- Pin dependency: `google-adk` (stable PyPI release).
- For "vibe coding" the agent later, `references/adk-python/llms-full.txt` is gold — point Cursor/Claude at it.
- Inspect `src/google/adk/` directly when ADK docs are ambiguous — code is authoritative.
- Companion repo `google/adk-samples` is worth grepping for example patterns (we haven't cloned it; consider cloning if we need more examples).
