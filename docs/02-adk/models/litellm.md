> **Source:** https://adk.dev/agents/models/litellm/
> **Fetched:** 2026-05-05

# LiteLLM model connector for ADK agents

## Overview

LiteLLM is a Python library providing a standardized, OpenAI-compatible interface to over 100+ LLMs from various providers. The ADK integrates with LiteLLM to enable access to models from OpenAI, Anthropic, Cohere, and others, supporting both remote and locally hosted models.

## Setup

1. **Install LiteLLM:**
```bash
pip install litellm
```

2. **Set Provider API Keys:** Configure API keys as environment variables for your chosen providers:

For OpenAI:
```bash
export OPENAI_API_KEY="YOUR_OPENAI_API_KEY"
```

For Anthropic (non-Agent Platform):
```bash
export ANTHROPIC_API_KEY="YOUR_ANTHROPIC_API_KEY"
```

Consult the [LiteLLM Providers Documentation](https://docs.litellm.ai/docs/providers) for other provider environment variable names.

## Example Implementation

```python
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm

# --- Example Agent using OpenAI's GPT-4o ---
# (Requires OPENAI_API_KEY)
agent_openai = LlmAgent(
    model=LiteLlm(model="openai/gpt-4o"),
    name="openai_agent",
    instruction="You are a helpful assistant powered by GPT-4o.",
    # ... other agent parameters
)

# --- Example Agent using Anthropic's Claude Haiku (non-Vertex) ---
# (Requires ANTHROPIC_API_KEY)
agent_claude_direct = LlmAgent(
    model=LiteLlm(model="anthropic/claude-3-haiku-20240307"),
    name="claude_direct_agent",
    instruction="You are an assistant powered by Claude Haiku.",
    # ... other agent parameters
)
```

## Windows Encoding Note

When using ADK agents with LiteLLM on Windows, set `PYTHONUTF8=1` to prevent UnicodeDecodeError:

```powershell
$env:PYTHONUTF8 = "1"
```
