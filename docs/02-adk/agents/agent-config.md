> **Source:** https://adk.dev/agents/config/
> **Fetched:** 2026-05-05

# Agent Config - Agent Development Kit (ADK)

## Overview

The Agent Config feature enables building ADK workflows using YAML files without writing code. This experimental feature allows developers and non-developers to assemble and run agents through configuration files.

**Basic example:**
```yaml
name: assistant_agent
model: gemini-flash-latest
description: A helper agent that can answer users' questions.
instruction: You are an agent to help answer users' various questions.
```

## Getting Started

### Setup Requirements

1. Install ADK Python libraries via the [Installation guide](https://adk.dev/get-started/installation/#python)
2. Verify installation: `adk --version`
3. Configure environment variables in `.env` file:
   - **For Google API access:** `GOOGLE_API_KEY=<your-key>` (from [Google AI Studio](https://aistudio.google.com/app/apikey))
   - **For Vertex AI access:** `GOOGLE_GENAI_USE_VERTEXAI=1`, `GOOGLE_CLOUD_PROJECT=<project>`, `GOOGLE_CLOUD_LOCATION=us-central1`

### Creating an Agent

```bash
adk create --type=config my_agent
```

This generates:
- `my_agent/root_agent.yaml` - agent configuration file
- `my_agent/.env` - environment variables

### Running Your Agent

Three execution options available:
- `adk web` - Web interface
- `adk run` - Terminal execution
- `adk api_server` - Service mode

### Programmatic Execution

**Python:**
```python
import asyncio
from google.adk.agents import config_agent_utils

async def main():
    agent = config_agent_utils.from_config("my_agent/root_agent.yaml")
    # ... continue execution

if __name__ == "__main__":
    asyncio.run(main())
```

**Java:**
```java
import com.google.adk.agents.BaseAgent;
import com.google.adk.agents.ConfigAgentUtils;

public class AgentApp {
    public static void main(String[] args) throws Exception {
        BaseAgent agent = ConfigAgentUtils.fromConfig("my_agent/root_agent.yaml");
        // ...
    }
}
```

## Configuration Examples

### Built-in Tool Example (Google Search)

```yaml
name: search_agent
model: gemini-flash-latest
description: 'an agent whose job it is to perform Google search queries and answer questions about the results.'
instruction: You are an agent whose job is to perform Google search queries and answer questions about the results.
tools:
  - name: google_search
```

### Custom Tool Example

```yaml
agent_class: LlmAgent
model: gemini-flash-latest
name: prime_agent
description: Handles checking if numbers are prime.
instruction: |
  You are responsible for checking whether numbers are prime.
  When asked to check primes, you must call the check_prime tool with a list of integers.
  Never attempt to determine prime numbers manually.
  Return the prime number results to the root agent.
tools:
  - name: ma_llm.check_prime
```

### Sub-Agents Example

```yaml
agent_class: LlmAgent
model: gemini-flash-latest
name: root_agent
description: Learning assistant that provides tutoring in code and math.
instruction: |
  You are a learning assistant that helps students with coding and math questions.
  
  You delegate coding questions to the code_tutor_agent and math questions to the math_tutor_agent.
  
  Follow these steps:
  1. If the user asks about programming or coding, delegate to the code_tutor_agent.
  2. If the user asks about math concepts or problems, delegate to the math_tutor_agent.
  3. Always provide clear explanations and encourage learning.
sub_agents:
  - config_path: code_tutor_agent.yaml
  - config_path: math_tutor_agent.yaml
```

## Deployment

Agent Config agents deploy identically to code-based agents using:
- [Cloud Run](https://adk.dev/deploy/cloud-run/)
- [Agent Runtime](https://adk.dev/deploy/agent-runtime/)

## Known Limitations

- **Model support:** Gemini models only
- **Languages:** Python and Java for tools/code
- **Supported tools:** `google_search`, `google_maps_grounding`, `load_artifacts`, `url_context`, `exit_loop`, `preload_memory`, `get_user_choice`, `enterprise_web_search`, `load_web_page`, `AgentTool`, `LongRunningFunctionTool`, `McpToolset`, `ExampleTool`, `VertexAiSearchTool`
- **Unsupported agent types:** `LangGraphAgent`, `A2aAgent`

## Resources

- [Agent Config Syntax Reference](https://adk.dev/api-reference/agentconfig/)
- [ADK Samples Repository](https://github.com/google/adk-python)
- [CLI Reference](https://adk.dev/api-reference/cli/)

---

**Status:** Experimental feature with active development
