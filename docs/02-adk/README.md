> **Source:** https://adk.dev/
> **Fetched:** 2026-05-05

# Agent Development Kit (ADK)

**Agent Development Kit (ADK)** is an open-source framework for building production-grade AI agents. It's available in Python, TypeScript, Go, and Java.

> "Build production agents, not prototypes."

## Key Repositories

- **Python**: https://github.com/google/adk-python
- **TypeScript**: https://github.com/google/adk-js
- **Go**: https://github.com/google/adk-go
- **Java**: https://github.com/google/adk-java

---

## Main Navigation

### Build Agents
- **Get Started**: Python, TypeScript, Go, Java quickstarts
- **Build Your Agent**: Multi-tool agents, agent teams, streaming agents, visual builder
- **Agents**: LLM agents, workflow agents (sequential/loop/parallel), custom agents, multi-agent systems, routing
- **Models**: Gemini, Gemma, Claude, Agent Platform hosted, Apigee AI Gateway, Ollama, vLLM, LiteLLM
- **Tools & Integrations**: Custom tools, function tools, MCP tools, OpenAPI tools, authentication
- **Skills**: Pre-built agent capabilities

### Run Agents
- **Agent Runtime**: Web interface, CLI, API server, ambient agents, resume capability, cancellation
- **Deployment**: Agent Runtime, Cloud Run, GKE
- **Observability**: Logging, metrics, traces
- **Evaluation**: Criteria, user simulation, environment simulation, custom metrics, optimization

### Components
- **Context**: Caching, compression
- **Sessions & Memory**: Sessions, state management, memory handling
- **Callbacks**: Types and design patterns
- **Artifacts, Events, Apps, Plugins**: Core architectural elements
- **MCP & A2A Protocol**: Agent-to-agent communication
- **Gemini Live API Toolkit**: Streaming capabilities
- **Grounding**: Google Search integration

---

## Quick Code Examples

### Python
```python
from google.adk import Agent
from google.adk.tools import google_search

agent = Agent(
    name="researcher",
    model="gemini-flash-latest",
    instruction="You help users research topics thoroughly.",
    tools=[google_search],
)
```

**Installation**: `pip install google-adk`

### TypeScript
```typescript
import { LlmAgent, GOOGLE_SEARCH } from '@google/adk';

const agent = new LlmAgent({
  name: 'researcher',
  model: 'gemini-flash-latest',
  instruction: 'You help users research topics thoroughly.',
  tools: [GOOGLE_SEARCH],
});
```

**Installation**: `npm install @google/adk`

### Go
```go
import "google.golang.org/adk/agent"

a := agent.New("researcher",
    agent.WithModel("gemini-flash-latest"),
    agent.WithInstruction("You help users research topics thoroughly."),
    agent.WithTools(googleSearch),
)
```

**Installation**: `go get google.golang.org/adk`

### Java
```java
import com.google.adk.agents.LlmAgent;
import com.google.adk.tools.GoogleSearchTool;

LlmAgent agent = LlmAgent.builder()
    .name("researcher")
    .model("gemini-flash-latest")
    .instruction("You help users research topics thoroughly.")
    .tools(new GoogleSearchTool())
    .build();
```

**Installation**: `com.google.adk:google-adk`

---

## Featured Sections

### Framework
> "Powerful simplicity. Built for scale."

The framework grows with your needs—from basic prompts and tool calls to multi-agent orchestration, graph-based workflows, and enterprise deployment.

**More**: https://adk.dev/get-started/about/

### Ecosystem
> "Open ecosystem. Connect everything."

ADK integrates with existing apps, multiple AI models, and extends agent capabilities for data access, resilience, and performance evaluation.

### AI Dev Tools
Agents can be written by humans and AI. Connect AI-powered development tools to generate capable agents rapidly.

**More**: https://adk.dev/tutorials/coding-with-ai/

### Evaluation
> "Go beyond vibes. Evaluate everything."

Visual debugging, open evaluation framework, user interaction simulation, custom metrics, and optimization tools.

---

## Frequently Asked Questions

**Can I use AI to code agents with ADK?**
Yes. The framework supports AI-powered development. Connect your coding assistant to ADK developer skills. See https://adk.dev/tutorials/coding-with-ai/

**What AI models does ADK support?**
ADK works with most generative AI models. Easy integration with Gemini and adapters for other providers including local models. Google Cloud hosting available for enterprises.

**What distinguishes ADK?**
It provides a professional, production-focused framework without excessive boilerplate. The structure is flexible for extending complexity as needed. Context management is optimized like source code—sessions, memory, outputs, and artifacts are structured with every token tracked and managed.

**How is context handled?**
> "Unlike tools that simply paste strings together until the context window overflows, ADK manages your context."

Sessions, memory, and artifacts are assembled into structured views. The system automatically filters irrelevant events, summarizes older turns, lazy-loads artifacts, and tracks token usage—with full customization available.

**How does ADK deploy to production?**
Deploy anywhere via containerization or use native one-command deployment to Google Cloud (Agent Runtime, Cloud Run, GKE). Cloud-deployed agents inherit managed infrastructure, authentication, Cloud Trace observability, and enterprise security without code changes.

**When should I use an agent framework?**
For complex, multi-step processes requiring managed, repeatable structures that run with minimal human input. Agent frameworks automate task initiation, manage iterative requests, handle tools and context, record data, run parallel jobs, manage failures, and enable task resumption.

---

## Images

| Alt Text | URL |
|---|---|
| logo (Agent Development Kit Logo) | https://adk.dev/assets/agent-development-kit.png |
| ADK Web Dev UI | https://adk.dev/assets/hp-adk-web1.png |
| ADK Integrations List | https://adk.dev/assets/integrations-list.png |
| ADK Web Eval UI | https://adk.dev/assets/adk-eval-case.gif |

---

## Footer

- License: https://github.com/google/adk-docs/blob/main/LICENSE
- Privacy: https://policies.google.com/privacy
- Built with: https://squidfunk.github.io/mkdocs-material/

Copyright Google 2026
