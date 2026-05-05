> **Source:** https://adk.dev/agents/models/agent-platform/
> **Fetched:** 2026-05-05

# Agent Platform hosted models for ADK agents

For enterprise-grade scalability, reliability, and integration with Google Cloud's MLOps ecosystem, you can use models deployed to Agent Platform Endpoints. This includes models from Model Garden or your own fine-tuned models.

**Integration Method:** Pass the full Agent Platform Endpoint resource string (`projects/PROJECT_ID/locations/LOCATION/endpoints/ENDPOINT_ID`) directly to the `model` parameter of `LlmAgent`.

## Agent Platform Setup

Ensure your environment is configured for Agent Platform:

1. **Authentication:** Use Application Default Credentials (ADC):
   ```bash
   gcloud auth application-default login
   ```

2. **Environment Variables:** Set your project and location:
   ```bash
   export GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID"
   export GOOGLE_CLOUD_LOCATION="YOUR_VERTEX_AI_LOCATION" # e.g., us-central1
   ```

3. **Enable Agent Platform Backend:** Crucially, ensure the `google-genai` library targets Agent Platform:
   ```bash
   export GOOGLE_GENAI_USE_VERTEXAI=TRUE
   ```

## Model Garden Deployments

Supported in ADK Python v0.2.0, Java v0.1.0

You can deploy various open and proprietary models from the [Model Garden](https://console.cloud.google.com/vertex-ai/model-garden) to an endpoint.

**Example (Python):**

```python
from google.adk.agents import LlmAgent
from google.genai import types # For config objects

# --- Example Agent using a Llama 3 model deployed from Model Garden ---

# Replace with your actual Agent Platform Endpoint resource name
llama3_endpoint = "projects/YOUR_PROJECT_ID/locations/us-central1/endpoints/YOUR_LLAMA3_ENDPOINT_ID"

agent_llama3_vertex = LlmAgent(
    model=llama3_endpoint,
    name="llama3_vertex_agent",
    instruction="You are a helpful assistant based on Llama 3, hosted on Agent Platform.",
    generate_content_config=types.GenerateContentConfig(max_output_tokens=2048),
    # ... other agent parameters
)
```

**Example (Java):**

```java
import com.google.adk.agents.LlmAgent;
import com.google.adk.models.Gemini;
import com.google.genai.types.GenerateContentConfig;

// ...

// Replace with your actual Agent Platform Endpoint resource name
String llama3Endpoint = "projects/YOUR_PROJECT_ID/locations/us-central1/endpoints/YOUR_LLAMA3_ENDPOINT_ID";

LlmAgent agentLlama3Vertex = LlmAgent.builder()
    .model(Gemini.builder()
        .modelName(llama3Endpoint)
        .build())
    .name("llama3_vertex_agent")
    .instruction("You are a helpful assistant based on Llama 3, hosted on Agent Platform.")
    .generateContentConfig(GenerateContentConfig.builder()
        .maxOutputTokens(2048)
        .build())
    // ... other agent parameters
    .build();
```

## Fine-tuned Model Endpoints

Supported in ADK Python v0.2.0, Java v0.1.0

Deploying your fine-tuned models (whether based on Gemini or other architectures supported by Agent Platform) results in an endpoint that can be used directly.

**Example (Python):**

```python
from google.adk.agents import LlmAgent

# --- Example Agent using a fine-tuned Gemini model endpoint ---

# Replace with your fine-tuned model's endpoint resource name
finetuned_gemini_endpoint = "projects/YOUR_PROJECT_ID/locations/us-central1/endpoints/YOUR_FINETUNED_ENDPOINT_ID"

agent_finetuned_gemini = LlmAgent(
    model=finetuned_gemini_endpoint,
    name="finetuned_gemini_agent",
    instruction="You are a specialized assistant trained on specific data.",
    # ... other agent parameters
)
```

**Example (Java):**

```java
import com.google.adk.agents.LlmAgent;
import com.google.adk.models.Gemini;

// ...

// Replace with your fine-tuned model's endpoint resource name
String finetunedGeminiEndpoint = "projects/YOUR_PROJECT_ID/locations/us-central1/endpoints/YOUR_FINETUNED_ENDPOINT_ID";

LlmAgent agentFinetunedGemini = LlmAgent.builder()
    .model(Gemini.builder()
        .modelName(finetunedGeminiEndpoint)
        .build())
    .name("finetuned_gemini_agent")
    .instruction("You are a specialized assistant trained on specific data.")
    // ... other agent parameters
    .build();
```

## Anthropic Claude on Agent Platform

Supported in ADK Python v0.2.0, Java v0.1.0

Some providers, like Anthropic, make their models available directly through Agent Platform.

**Integration Method:** Uses the direct model string (e.g., `"claude-3-sonnet@20240229"`), but requires manual registration within ADK.

**Why Registration?** "ADK's registry automatically recognizes `gemini-*` strings and standard Agent Platform endpoint strings" but for other model types, you must explicitly register them.

### Python Setup:

1. **Agent Platform Environment:** Ensure the consolidated Agent Platform setup (ADC, Env Vars, `GOOGLE_GENAI_USE_VERTEXAI=TRUE`) is complete.

2. **Install Provider Library:** Install the necessary client library configured for Agent Platform.
   ```bash
   pip install "anthropic[vertex]"
   ```

3. **Register Model Class:** Add this code near the start of your application, before creating an agent using the Claude model string:
   ```python
   # Required for using Claude model strings directly via Agent Platform with LlmAgent
   from google.adk.models.anthropic_llm import Claude
   from google.adk.models.registry import LLMRegistry

   LLMRegistry.register(Claude)
   ```

**Python Example:**

```python
from google.adk.agents import LlmAgent
from google.adk.models.anthropic_llm import Claude # Import needed for registration
from google.adk.models.registry import LLMRegistry # Import needed for registration
from google.genai import types

# --- Register Claude class (do this once at startup) ---
LLMRegistry.register(Claude)

# --- Example Agent using Claude 3 Sonnet on Agent Platform ---

# Standard model name for Claude 3 Sonnet on Agent Platform
claude_model_vertexai = "claude-3-sonnet@20240229"

agent_claude_vertexai = LlmAgent(
    model=claude_model_vertexai, # Pass the direct string after registration
    name="claude_vertexai_agent",
    instruction="You are an assistant powered by Claude 3 Sonnet on Agent Platform.",
    generate_content_config=types.GenerateContentConfig(max_output_tokens=4096),
    # ... other agent parameters
)
```

### Java Setup:

1. **Agent Platform Environment:**
   - Ensure your Google Cloud project and region are correctly set up.
   - **Application Default Credentials (ADC):** Make sure ADC is configured correctly in your environment by running `gcloud auth application-default login`. The Java client libraries use these credentials to authenticate with Agent Platform.

2. **Provider Library Dependencies:** The ADK core library often includes the necessary client libraries for common third-party models on Agent Platform (like Anthropic's required classes) as transitive dependencies.

3. **Instantiate and Configure the Model:** When creating your `LlmAgent`, instantiate the `Claude` class and configure its `VertexBackend`.

**Java Example:**

```java
import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import com.anthropic.vertex.backends.VertexBackend;
import com.google.adk.agents.LlmAgent;
import com.google.adk.models.Claude; // ADK's wrapper for Claude
import com.google.auth.oauth2.GoogleCredentials;
import java.io.IOException;

// ... other imports

public class ClaudeVertexAiAgent {

    public static LlmAgent createAgent() throws IOException {
        // Model name for Claude 3 Sonnet on Agent Platform (or other versions)
        String claudeModelVertexAi = "claude-3-7-sonnet"; // Or any other Claude model

        // Configure the AnthropicOkHttpClient with the VertexBackend
        AnthropicClient anthropicClient = AnthropicOkHttpClient.builder()
            .backend(
                VertexBackend.builder()
                    .region("us-east5") // Specify your Agent Platform region
                    .project("your-gcp-project-id") // Specify your GCP Project ID
                    .googleCredentials(GoogleCredentials.getApplicationDefault())
                    .build())
            .build();

        // Instantiate LlmAgent with the ADK Claude wrapper
        LlmAgent agentClaudeVertexAi = LlmAgent.builder()
            .model(new Claude(claudeModelVertexAi, anthropicClient)) // Pass the Claude instance
            .name("claude_vertexai_agent")
            .instruction("You are an assistant powered by Claude 3 Sonnet on Agent Platform.")
            // .generateContentConfig(...) // Optional: Add generation config if needed
            // ... other agent parameters
            .build();

        return agentClaudeVertexAi;
    }

    public static void main(String[] args) {
        try {
            LlmAgent agent = createAgent();
            System.out.println("Successfully created agent: " + agent.name());
            // Here you would typically set up a Runner and Session to interact with the agent
        } catch (IOException e) {
            System.err.println("Failed to create agent: " + e.getMessage());
            e.printStackTrace();
        }
    }
}
```

## Open Models on Agent Platform

Supported in ADK Python v0.1.0, Java v0.1.0

Agent Platform offers a curated selection of open-source models, such as Meta Llama, through Model-as-a-Service (MaaS). These models are accessible via managed APIs. For a full list of available options, see the [Agent Platform open models for MaaS](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/maas/use-open-models#open-models) documentation.

### Python:

You can use the [LiteLLM](https://docs.litellm.ai/) library to access open models like Meta's Llama on Agent Platform MaaS.

**Integration Method:** Use the `LiteLlm` wrapper class and set it as the `model` parameter of `LlmAgent`. Make sure you go through the [LiteLLM model connector for ADK agents](https://adk.dev/agents/models/litellm/#litellm-model-connector-for-adk-agents) documentation.

**Setup:**

1. **Agent Platform Environment:** Ensure the consolidated Agent Platform setup (ADC, Env Vars, `GOOGLE_GENAI_USE_VERTEXAI=TRUE`) is complete.

2. **Install LiteLLM:**
   ```bash
   pip install litellm
   ```

**Example:**

```python
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm

# --- Example Agent using Meta's Llama 4 Scout ---
agent_llama_vertexai = LlmAgent(
    model=LiteLlm(model="vertex_ai/meta/llama-4-scout-17b-16e-instruct-maas"), # LiteLLM model string format
    name="llama4_agent",
    instruction="You are a helpful assistant powered by Llama 4 Scout.",
    # ... other agent parameters
)
```

## Images

- ![logo](https://cloud.google.com/vertex-ai/generative-ai/docs/adk/assets/agent-development-kit.png)

## Related Links

- [Gemini](https://adk.dev/agents/models/google-gemini/)
- [Gemma](https://adk.dev/agents/models/google-gemma/)
- [Claude](https://adk.dev/agents/models/anthropic/)
- [Apigee AI Gateway](https://adk.dev/agents/models/apigee/)
- [Model routing](https://adk.dev/agents/models/routing/)
- [Ollama](https://adk.dev/agents/models/ollama/)
- [vLLM](https://adk.dev/agents/models/vllm/)
- [LiteLLM](https://adk.dev/agents/models/litellm/)
- [LiteRT-LM](https://adk.dev/agents/models/litert-lm/)
- [Model Garden](https://console.cloud.google.com/vertex-ai/model-garden)
