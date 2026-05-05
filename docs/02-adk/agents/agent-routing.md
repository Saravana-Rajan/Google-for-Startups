> **Source:** https://adk.dev/agents/routing/
> **Fetched:** 2026-05-05

# Agent Routing - Agent Development Kit (ADK)

## Overview

Agent routing is an experimental TypeScript feature (ADK v1.0.0+) that enables selection of which agent handles each invocation at runtime. As the documentation states: "When building agents for different tasks, you can define a routing function that selects which one handles each invocation at runtime."

## Key Concepts

**RoutedAgent vs. Other Approaches:**
- Differs from workflow agents (SequentialAgent, ParallelAgent) which orchestrate agents in fixed patterns
- Distinct from LLM-driven delegation where the model decides handoffs
- Uses explicit routing function selecting **one** agent per invocation

## How Routing Works

The router function signature:
```typescript
type AgentRouter = (
  agents: Readonly<Record<string, BaseAgent>>,
  context: InvocationContext,
  errorContext?: { failedKeys: ReadonlySet<string>; lastError: unknown }
) => Promise<string | undefined> | string | undefined;
```

**Failover behavior:**
- Initial call: router selects agent without error context
- On failure (before events): router called again with error details
- After events yielded: error propagates without retry
- Previously failed keys cannot be re-selected
- Returning `undefined` stops routing and throws last error

## Use Cases

### 1. Basic Configuration-Based Routing
Route between agents based on external configuration that changes at runtime.

### 2. Fallback on Error
Router receives `errorContext.failedKeys` to avoid re-selecting failed agents and can select fallback alternatives.

### 3. Planning Mode
"A router can read any external state to select between agents with different instructions, models, and tools." Example: basic agent with read/write tools vs. planning agent with read-only access and more powerful model.

### 4. Auto-Routing by Complexity
Router can call a lightweight classifier model to categorize input complexity and route accordingly. The router function supports async operations for preprocessing.

## Resources

- **Documentation:** https://adk.dev/agents/routing/
- **GitHub Repository:** https://github.com/google/adk-js
- **Related:** Model routing available at https://adk.dev/agents/models/routing/

## Status

Experimental feature. Feedback welcome on [GitHub issues](https://github.com/google/adk-js/issues/new?template=feature_request.md).
