> **Source:** https://adk.dev/agents/models/google-gemini/
> **Fetched:** 2026-05-05

# Google Gemini Models for ADK Agents

## Overview

Google's Agent Development Kit (ADK) provides comprehensive support for Gemini models across multiple programming languages. The documentation covers authentication methods, model configuration, and troubleshooting guidance.

## Key Features Supported

According to the page, ADK "provides support for many Gemini features, including Code Execution, Google Search, Context caching, Computer use and the Interactions API."

## Authentication Methods

The documentation outlines three primary authentication approaches:

### 1. Google AI Studio (Simplest)
- Uses API Key authentication
- Retrieve key from https://aistudio.google.com/apikey
- Set environment variables: `GOOGLE_API_KEY` and `GOOGLE_GENAI_USE_VERTEXAI=FALSE`

### 2. Google Cloud Agent Platform - Method A (Local Development)
- Uses Application Default Credentials (ADC)
- Command: `gcloud auth application-default login`
- Requires `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` variables
- Set `GOOGLE_GENAI_USE_VERTEXAI=TRUE`

### 3. Google Cloud Agent Platform - Method B (Express Mode)
- API-key-based setup for rapid prototyping
- Set `GOOGLE_GENAI_API_KEY` and `GOOGLE_GENAI_USE_VERTEXAI=TRUE`

### 4. Service Account (Production)
- Standard method for deployed applications
- Uses `GOOGLE_APPLICATION_CREDENTIALS` pointing to service account key file
- Requires "Agent Platform User" role assignment

## Code Examples

The documentation provides implementation examples in Python, TypeScript, Go, and Java. A basic Python example demonstrates:

```python
from google.adk.agents import LlmAgent

agent_gemini_flash = LlmAgent(
    model="gemini-flash-latest",
    name="gemini_flash_agent",
    instruction="You are a fast and helpful Gemini assistant.",
)
```

## Troubleshooting

The page addresses Error Code 429 (RESOURCE_EXHAUSTED) with two mitigation strategies:
- Request higher quota limits
- Enable client-side retries via `HttpRetryOptions` configuration

## Interactions API (Python v1.21.0+)

The alternative Interactions API enables stateful conversations by chaining interactions using `previous_interaction_id` rather than sending full conversation history. Enable with `use_interactions_api=True` parameter.

**Key Limitation**: The Interactions API does not support mixing custom function tools with built-in tools; use `bypass_multi_tools_limit=True` parameter to convert built-in tools to function tools.

## Important Notes

- Model selector `gemini-flash-latest` may not work with regional endpoints; use specific version strings instead
- Credentials should never be exposed publicly; use Google Cloud Secret Manager for production
- Check official documentation for latest model names and preview version availability

## Language Support

Documentation includes code samples for: Python, TypeScript, Go, and Java (ADK versions v0.1.0 to v0.2.0 depending on language).
