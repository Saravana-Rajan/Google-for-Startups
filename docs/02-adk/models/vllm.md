> **Source:** https://adk.dev/agents/models/vllm/
> **Fetched:** 2026-05-05

# vLLM model host for ADK agents

## Overview

vLLM enables efficient model hosting with OpenAI-compatible API endpoints. ADK agents can integrate with vLLM through the LiteLLM library.

**Supported in ADK Python v0.1.0**

## Setup

1. **Deploy Model:** Deploy a model using vLLM and note the API base URL (e.g., `https://your-vllm-endpoint.run.app/v1`).
   - Ensure the endpoint supports OpenAI-compatible tool/function calling with flags like `--enable-auto-tool-choice` and `--tool-call-parser` as needed.

2. **Authentication:** Configure how your endpoint handles authentication (API key, bearer token, etc.).

## Integration Example

```python
import subprocess
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm

# Endpoint URL provided by your vLLM deployment
api_base_url = "https://your-vllm-endpoint.run.app/v1"

# Model name as recognized by your vLLM endpoint configuration
model_name_at_endpoint = "hosted_vllm/google/gemma-4-E4B-it"

# Authentication (Example: using gcloud identity token for a Cloud Run deployment)
try:
    gcloud_token = subprocess.check_output(
        ["gcloud", "auth", "print-identity-token", "-q"]
    ).decode().strip()
    auth_headers = {"Authorization": f"Bearer {gcloud_token}"}
except Exception as e:
    print(f"Warning: Could not get gcloud token - {e}. Endpoint might be unsecured or require different auth.")
    auth_headers = None

agent_vllm = LlmAgent(
    model=LiteLlm(
        model=model_name_at_endpoint,
        api_base=api_base_url,
        # This extra_body values specific to Gemma 4.
        extra_body={
            "chat_template_kwargs": {
                "enable_thinking": True  # Enable thinking
            },
            "skip_special_tokens": False  # Should be set to False
        },
        # Pass authentication headers if needed
        extra_headers=auth_headers,
        # Alternatively, if endpoint uses an API key:
        # api_key="YOUR_ENDPOINT_API_KEY"
    ),
    name="vllm_agent",
    instruction="You are a helpful assistant running on a self-hosted vLLM endpoint.",
    # ... other agent parameters
)
```
