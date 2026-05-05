> **Source:** https://adk.dev/agents/models/apigee/
> **Fetched:** 2026-05-05

# Apigee AI Gateway for ADK Agents

## Overview

[Apigee](https://docs.cloud.google.com/apigee/docs/api-platform/get-started/what-apigee) offers an [AI Gateway](https://cloud.google.com/solutions/apigee-ai) for managing generative AI model traffic with enterprise capabilities:

- **Model Safety:** Security policies like Model Armor
- **Traffic Governance:** Rate Limiting and Token Limiting
- **Performance:** Semantic Caching and model routing
- **Monitoring & Visibility:** Granular analysis and auditing

Supported versions: Python v1.18.0+, Java v0.4.0+

## Example Implementation

### Python

```python
from google.adk.agents import LlmAgent
from google.adk.models.apigee_llm import ApigeeLlm

# Instantiate the ApigeeLlm wrapper
model = ApigeeLlm(
    model="apigee/gemini-flash-latest",
    proxy_url=f"https://{APIGEE_PROXY_URL}",
    custom_headers={"foo": "bar"}
)

# Pass the configured model wrapper to your LlmAgent
agent = LlmAgent(
    model=model,
    name="my_governed_agent",
    instruction="You are a helpful assistant powered by Gemini and governed by Apigee.",
)
```

### Java

```java
import com.google.adk.agents.LlmAgent;
import com.google.adk.models.ApigeeLlm;
import com.google.common.collect.ImmutableMap;

ApigeeLlm apigeeLlm = ApigeeLlm.builder()
    .modelName("apigee/gemini-flash-latest")
    .proxyUrl(APIGEE_PROXY_URL)
    .customHeaders(ImmutableMap.of("foo", "bar"))
    .build();

LlmAgent agent = LlmAgent.builder()
    .model(apigeeLlm)
    .name("my_governed_agent")
    .description("my_governed_agent")
    .instruction("You are a helpful assistant powered by Gemini and governed by Apigee.")
    .build();
```

## Key Parameters

- **model:** Apigee route to your model (e.g., "apigee/gemini-flash-latest")
- **proxy_url:** Deployed Apigee proxy URL with base path
- **custom_headers:** Authentication/authorization headers (e.g., API key)

For full implementation details, see the [Hello World Apigee LLM sample](https://github.com/google/adk-python/tree/main/contributing/samples/hello_world_apigeellm).
