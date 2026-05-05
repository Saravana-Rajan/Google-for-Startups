> **Source:** https://adk.dev/agents/workflow-agents/
> **Fetched:** 2026-05-05

# Workflow Agents

**Supported in ADK:** Python, TypeScript, Go, Java

## Overview

This section introduces "workflow agents" — **specialized agents that control the execution flow of sub-agents**.

Workflow agents are specialized components in ADK designed purely for **orchestrating the execution flow of sub-agents**. Their primary role is to manage *how* and *when* other agents run, defining the control flow of a process.

Unlike LLM Agents, which use Large Language Models for dynamic reasoning and decision-making, Workflow Agents operate based on **predefined logic**. They determine execution sequence according to their type without consulting an LLM for orchestration itself. This results in **deterministic and predictable execution patterns**.

## Core Workflow Agent Types

ADK provides three core workflow agent types, each implementing a distinct execution pattern:

### Sequential Agents
Executes sub-agents one after another, in sequence.
[Learn more](https://adk.dev/agents/workflow-agents/sequential-agents/)

### Loop Agents
**Repeatedly** executes sub-agents until a specific termination condition is met.
[Learn more](https://adk.dev/agents/workflow-agents/loop-agents/)

### Parallel Agents
Executes multiple sub-agents in parallel.
[Learn more](https://adk.dev/agents/workflow-agents/parallel-agents/)

## Why Use Workflow Agents?

Workflow agents provide essential capabilities when explicit control over task execution is needed:

- **Predictability:** "The flow of execution is guaranteed based on the agent type and configuration."
- **Reliability:** Ensures tasks run in the required order or pattern consistently.
- **Structure:** Allows building complex processes by composing agents within clear control structures.

While workflow agents manage control flow deterministically, their sub-agents can be any agent type, including LLM Agent instances. This enables combining structured process control with flexible, LLM-powered task execution.

---

## Images

- ![Agent Development Kit logo](https://adk.dev/assets/agent-development-kit.png)
