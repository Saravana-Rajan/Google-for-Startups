> **Source:** https://adk.dev/agents/multi-agents/
> **Fetched:** 2026-05-05

# Multi-Agent Systems in ADK

## Overview

The Agent Development Kit (ADK) enables building sophisticated multi-agent systems by composing multiple `BaseAgent` instances. According to the documentation, "a multi-agent system is an application where different agents...collaborate or coordinate to achieve a larger goal."

## 1. ADK Primitives for Agent Composition

### 1.1 Agent Hierarchy (Parent Agent, Sub Agents)

The foundation involves creating parent-child relationships through the `sub_agents` parameter. Key points:

- Agents form a tree structure with automatic `parent_agent` assignment
- Each agent instance can only have one parent (attempting multiple parents raises `ValueError`)
- Navigate hierarchy using `agent.parent_agent` or `agent.find_agent(name)`

### 1.2 Workflow Agents as Orchestrators

ADK provides three specialized orchestrator agents:

**SequentialAgent**
- Executes sub_agents sequentially in order
- Passes identical `InvocationContext` to all children
- Enables easy state passing via shared session

**ParallelAgent**
- Executes sub_agents concurrently
- Modifies `InvocationContext.branch` for each child
- All children access same shared `session.state` despite different branches

**LoopAgent**
- Executes sub_agents sequentially in a loop
- Terminates on `max_iterations` or when sub-agent returns `escalate=True`
- Maintains shared state across loop iterations

### 1.3 Interaction & Communication Mechanisms

**a) Shared Session State (`session.state`)**

"One agent (or its tool/callback) writes a value...and a subsequent agent reads it." The `output_key` property on `LlmAgent` automatically saves final responses to state keys.

**b) LLM-Driven Delegation (Agent Transfer)**

- LLM generates function call: `transfer_to_agent(agent_name='target_agent_name')`
- AutoFlow intercepts and routes execution
- Requires clear instructions and target agent descriptions
- Nature: Dynamic, flexible LLM-based routing

**c) Explicit Invocation (AgentTool)**

- Wraps target agent in `AgentTool`
- Included in parent's `tools` list
- LLM generates function calls targeting the tool
- Framework executes agent and returns response

## 2. Common Multi-Agent Patterns

### Coordinator/Dispatcher Pattern

Central `LlmAgent` routes requests to specialized sub_agents using either LLM-driven delegation or explicit invocation via `AgentTool`.

### Sequential Pipeline Pattern

`SequentialAgent` implements fixed-order multistep processes where earlier agents write results (via `output_key`) that later agents read from shared state.

### Parallel Fan-Out/Gather Pattern

`ParallelAgent` runs independent tasks concurrently, followed by aggregation agent in sequential wrapper that reads multiple state keys.

### Hierarchical Task Decomposition

Multi-level agent tree where higher-level agents break down complex goals and delegate to lower-level agents using `AgentTool` or LLM transfer.

### Review/Critique Pattern (Generator-Critic)

`SequentialAgent` containing Generator and Reviewer agents where generator uses `output_key` and reviewer reads that state key to provide feedback.

### Iterative Refinement Pattern

`LoopAgent` containing agents that progressively improve results stored in session state until quality threshold met or iteration limit reached.

### Human-in-the-Loop Pattern

Agents can request human input and wait for responses before proceeding, enabling collaborative workflows.

## Key Code Examples

**Defining Agent Hierarchy (Python):**
```python
from google.adk.agents import LlmAgent, BaseAgent

greeter = LlmAgent(name="Greeter", model="gemini-flash-latest")
task_doer = BaseAgent(name="TaskExecutor")

coordinator = LlmAgent(
    name="Coordinator",
    model="gemini-flash-latest",
    description="I coordinate greetings and tasks.",
    sub_agents=[greeter, task_doer]
)
```

**Sequential Pipeline (Python):**
```python
from google.adk.agents import SequentialAgent, LlmAgent

step1 = LlmAgent(name="Step1_Fetch", output_key="data")
step2 = LlmAgent(name="Step2_Process", instruction="Process data from {data}.")

pipeline = SequentialAgent(name="MyPipeline", sub_agents=[step1, step2])
```

**Parallel Execution (Python):**
```python
from google.adk.agents import ParallelAgent, LlmAgent

fetchWeather = LlmAgent(name="WeatherFetcher", output_key="weather")
fetchNews = LlmAgent(name="NewsFetcher", output_key="news")

gatherer = ParallelAgent(name="InfoGatherer", sub_agents=[fetchWeather, fetchNews])
```

## Supported Languages

- Python (ADK v0.1.0+)
- TypeScript (v0.2.0+)
- Go (v0.1.0+)
- Java (v0.1.0+)

## Images in Document

No images are included in this documentation page.
