> **Source:** https://adk.dev/tools-custom/
> **Fetched:** 2026-05-05

# Custom Tools for ADK

## What is a Tool?

In ADK, "a Tool represents a specific capability provided to an AI agent, enabling it to perform actions and interact with the world beyond its core text generation and reasoning abilities."

Tools function as modular code components—functions, class methods, or specialized agents—designed to execute distinct, predefined tasks, typically involving external system interactions.

### Key Characteristics

- **Action-Oriented:** Tools perform specific actions for agents, such as searching information, calling APIs, or performing calculations
- **Extends Agent capabilities:** They empower agents to access real-time information, affect external systems, and overcome training data limitations
- **Execute predefined logic:** Tools execute developer-defined logic without independent reasoning capabilities; the LLM reasons about which tool to use and when

## How Agents Use Tools

The process follows these steps:

1. **Reasoning:** The agent's LLM analyzes system instruction, conversation history, and user request
2. **Selection:** The LLM decides which tool to execute based on available tools and their docstrings
3. **Invocation:** The LLM generates required arguments and triggers tool execution
4. **Observation:** The agent receives the tool's output
5. **Finalization:** The agent incorporates the output into ongoing reasoning

## Tool Types in ADK

ADK supports:

1. **Function Tools:** Developer-created tools tailored to specific application needs
   - Functions/Methods: Standard synchronous functions or methods
   - Agents-as-Tools: Use another agent as a tool for a parent agent
   - Long Running Function Tools: Support for asynchronous operations

2. **Built-in Tools:** Ready-to-use tools provided by the framework (e.g., Google Search, Code Execution, RAG)

3. **Third-Party Tools:** Seamlessly integrated tools from external libraries

## Referencing Tool in Agent's Instructions

You can reference tools by their function name. "If the tool's function name and docstring are sufficiently descriptive, your instructions can primarily focus on when the LLM should utilize the tool."

**Important:** Clearly instruct agents on handling different return values. For example, specify whether the agent should retry operations, abandon tasks, or request additional information upon error responses.

Sequential tool usage is supported, where one tool's output serves as another's input. "Describe the intended sequence of tool usage within the agent's instructions to guide the model through necessary steps."

### Example

**Python:**
```python
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

APP_NAME="weather_sentiment_agent"
USER_ID="user1234"
SESSION_ID="1234"
MODEL_ID="gemini-2.0-flash"

def get_weather_report(city: str) -> dict:
    """Retrieves the current weather report for a specified city.

    Returns:
        dict: A dictionary containing weather information with 'status' key.
    """
    if city.lower() == "london":
        return {"status": "success", "report": "The current weather in London is cloudy with a temperature of 18 degrees Celsius and a chance of rain."}
    elif city.lower() == "paris":
        return {"status": "success", "report": "The weather in Paris is sunny with a temperature of 25 degrees Celsius."}
    else:
        return {"status": "error", "error_message": f"Weather information for '{city}' is not available."}

def analyze_sentiment(text: str) -> dict:
    """Analyzes the sentiment of the given text.

    Returns:
        dict: A dictionary with 'sentiment' and 'confidence' score.
    """
    if "good" in text.lower() or "sunny" in text.lower():
        return {"sentiment": "positive", "confidence": 0.8}
    elif "rain" in text.lower() or "bad" in text.lower():
        return {"sentiment": "negative", "confidence": 0.7}
    else:
        return {"sentiment": "neutral", "confidence": 0.6}

weather_tool = FunctionTool(func=get_weather_report)
sentiment_tool = FunctionTool(func=analyze_sentiment)

weather_sentiment_agent = Agent(
    model=MODEL_ID,
    name='weather_sentiment_agent',
    instruction="""You are a helpful assistant that provides weather information and analyzes sentiment.
**If the user asks about weather in a city, use 'get_weather_report' tool.**
**If the tool returns 'success', provide the weather report.**
**If it returns 'error', inform the user and ask for another city.**
**After providing a weather report, if the user gives feedback, use 'analyze_sentiment' tool.**
You can handle these tasks sequentially if needed.""",
    tools=[weather_tool, sentiment_tool]
)
```

**TypeScript:**
```typescript
import { LlmAgent, FunctionTool, InMemoryRunner, isFinalResponse, stringifyContent } from '@google/adk';
import { z } from "zod";
import { Content, createUserContent } from "@google/genai";

function getWeatherReport(params: { city: string }): Record<string, any> {
    if (params.city.toLowerCase().includes("london")) {
        return {
            "status": "success",
            "report": "The current weather in London is cloudy with a temperature of 18 degrees Celsius and a chance of rain.",
        };
    }
    if (params.city.toLowerCase().includes("paris")) {
        return {
            "status": "success",
            "report": "The weather in Paris is sunny with a temperature of 25 degrees Celsius.",
        };
    }
    return {
        "status": "error",
        "error_message": `Weather information for '${params.city}' is not available.`,
    };
}

function analyzeSentiment(params: { text: string }): Record<string, any> {
    if (params.text.includes("cloudy") || params.text.includes("rain")) {
        return { "status": "success", "sentiment": "negative" };
    }
    if (params.text.includes("sunny")) {
        return { "status": "success", "sentiment": "positive" };
    }
    return { "status": "success", "sentiment": "neutral" };
}

const weatherTool = new FunctionTool({
    name: "get_weather_report",
    description: "Retrieves the current weather report for a specified city.",
    parameters: z.object({
        city: z.string().describe("The city to get the weather for."),
    }),
    execute: getWeatherReport,
});

const sentimentTool = new FunctionTool({
    name: "analyze_sentiment",
    description: "Analyzes the sentiment of a given text.",
    parameters: z.object({
        text: z.string().describe("The text to analyze the sentiment of."),
    }),
    execute: analyzeSentiment,
});

const instruction = `
    You are a helpful assistant that checks weather and analyzes sentiment.
    Follow these steps:
    1. Use 'get_weather_report' tool for the requested city.
    2. If error, inform the user and stop.
    3. If successful, use 'analyze_sentiment' tool on the weather report.
    4. Provide a summary including weather and sentiment.
`;

const agent = new LlmAgent({
    name: "weather_sentiment_agent",
    instruction: instruction,
    tools: [weatherTool, sentimentTool],
    model: "gemini-2.5-flash"
});
```

**Go:**
```go
package main

import (
    "context"
    "fmt"
    "log"
    "strings"
    "google.golang.org/adk/agent"
    "google.golang.org/adk/agent/llmagent"
    "google.golang.org/adk/model/gemini"
    "google.golang.org/adk/runner"
    "google.golang.org/adk/session"
    "google.golang.org/adk/tool"
    "google.golang.org/adk/tool/functiontool"
    "google.golang.org/genai"
)

type getWeatherReportArgs struct {
    City string `json:"city" jsonschema:"The city for which to get the weather report."`
}

type getWeatherReportResult struct {
    Status string `json:"status"`
    Report string `json:"report,omitempty"`
}

func getWeatherReport(ctx tool.Context, args getWeatherReportArgs) (getWeatherReportResult, error) {
    if strings.ToLower(args.City) == "london" {
        return getWeatherReportResult{Status: "success", Report: "The current weather in London is cloudy with a temperature of 18 degrees Celsius and a chance of rain."}, nil
    }
    if strings.ToLower(args.City) == "paris" {
        return getWeatherReportResult{Status: "success", Report: "The weather in Paris is sunny with a temperature of 25 degrees Celsius."}, nil
    }
    return getWeatherReportResult{}, fmt.Errorf("weather information for '%s' is not available.", args.City)
}

type analyzeSentimentArgs struct {
    Text string `json:"text" jsonschema:"The text to analyze for sentiment."`
}

type analyzeSentimentResult struct {
    Sentiment  string  `json:"sentiment"`
    Confidence float64 `json:"confidence"`
}

func analyzeSentiment(ctx tool.Context, args analyzeSentimentArgs) (analyzeSentimentResult, error) {
    if strings.Contains(strings.ToLower(args.Text), "good") || strings.Contains(strings.ToLower(args.Text), "sunny") {
        return analyzeSentimentResult{Sentiment: "positive", Confidence: 0.8}, nil
    }
    if strings.Contains(strings.ToLower(args.Text), "rain") || strings.Contains(strings.ToLower(args.Text), "bad") {
        return analyzeSentimentResult{Sentiment: "negative", Confidence: 0.7}, nil
    }
    return analyzeSentimentResult{Sentiment: "neutral", Confidence: 0.6}, nil
}
```

**Java:**
```java
import com.google.adk.agents.LlmAgent;
import com.google.adk.runner.Runner;
import com.google.adk.sessions.InMemorySessionService;
import com.google.adk.tools.FunctionTool;
import com.google.adk.tools.ToolContext;
import com.google.common.collect.ImmutableList;
import com.google.genai.types.Content;
import com.google.genai.types.Part;
import java.util.HashMap;
import java.util.Map;

public class WeatherSentimentAgentApp {

  private static final String APP_NAME = "weather_sentiment_agent";
  private static final String USER_ID = "user1234";
  private static final String SESSION_ID = "1234";
  private static final String MODEL_ID = "gemini-2.0-flash";

  public static Map<String, Object> getWeatherReport(
      String city,
      ToolContext toolContext) {
    Map<String, Object> response = new HashMap<>();

    if (city.toLowerCase().equals("london")) {
      response.put("status", "success");
      response.put("report", "The current weather in London is cloudy with a temperature of 18 degrees Celsius and a chance of rain.");
    } else if (city.toLowerCase().equals("paris")) {
      response.put("status", "success");
      response.put("report", "The weather in Paris is sunny with a temperature of 25 degrees Celsius.");
    } else {
      response.put("status", "error");
      response.put("error_message", String.format("Weather information for '%s' is not available.", city));
    }
    return response;
  }

  public static Map<String, Object> analyzeSentiment(
      String text,
      ToolContext toolContext) {
    Map<String, Object> response = new HashMap<>();
    String lowerText = text.toLowerCase();
    if (lowerText.contains("good") || lowerText.contains("sunny")) {
      response.put("sentiment", "positive");
      response.put("confidence", 0.8);
    } else if (lowerText.contains("rain") || lowerText.contains("bad")) {
      response.put("sentiment", "negative");
      response.put("confidence", 0.7);
    } else {
      response.put("sentiment", "neutral");
      response.put("confidence", 0.6);
    }
    return response;
  }

  public static void main(String[] args) throws NoSuchMethodException {
    FunctionTool weatherTool = FunctionTool.create(
        WeatherSentimentAgentApp.class.getMethod("getWeatherReport", String.class, ToolContext.class));

    FunctionTool sentimentTool = FunctionTool.create(
        WeatherSentimentAgentApp.class.getMethod("analyzeSentiment", String.class, ToolContext.class));

    LlmAgent weatherSentimentAgent = LlmAgent.builder()
        .model(MODEL_ID)
        .name("weather_sentiment_agent")
        .description("Weather Sentiment Agent")
        .instruction("You are a helpful assistant that provides weather information and analyzes sentiment...")
        .tools(ImmutableList.of(weatherTool, sentimentTool))
        .build();

    InMemorySessionService sessionService = new InMemorySessionService();
    Runner runner = new Runner(weatherSentimentAgent, APP_NAME, null, sessionService);
  }
}
```

## Tool Context

For advanced scenarios, ADK allows accessing additional contextual information within tool functions by including the special parameter `tool_context: ToolContext`. ADK automatically provides a ToolContext instance when the tool is called during agent execution.

ToolContext provides:

- **`state: State`**: Read and modify the current session's state. Changes are tracked and persisted.
- **`actions: EventActions`**: Influence the agent's subsequent actions after the tool runs.
- **`function_call_id: str`**: The unique identifier for this specific tool invocation.
- **`function_call_event_id: str`**: Unique identifier of the event triggering the tool call.
- **`auth_response: Any`**: Contains authentication response/credentials if authentication was handled before the tool call.
- **Access to Services**: Methods to interact with configured services like Artifacts and Memory.

**Note:** "You shouldn't include the `tool_context` parameter in the tool function docstring. Since `ToolContext` is automatically injected by the ADK framework after the LLM decides to call the tool function, it is not relevant for the LLM's decision-making."

### State Management

The `tool_context.state` attribute provides direct read and write access to session state. It behaves like a dictionary and ensures modifications are tracked and persisted by the session service.

- **Reading State:** Use standard dictionary access or `.get()` method
- **Writing State:** Assign values directly; changes are recorded as state deltas
- **State Prefixes:**
  - `app:*`: Shared across all application users
  - `user:*`: Specific to the current user across all sessions
  - (No prefix): Specific to the current session
  - `temp:*`: Temporary, not persisted across invocations

#### Example

**Python:**
```python
from google.adk.tools import ToolContext, FunctionTool

def update_user_preference(preference: str, value: str, tool_context: ToolContext):
    """Updates a user-specific preference."""
    user_prefs_key = "user:preferences"
    preferences = tool_context.state.get(user_prefs_key, {})
    preferences[preference] = value
    tool_context.state[user_prefs_key] = preferences
    print(f"Tool: Updated user preference '{preference}' to '{value}'")
    return {"status": "success", "updated_preference": preference}

pref_tool = FunctionTool(func=update_user_preference)
```

**TypeScript:**
```typescript
import { Context } from '@google/adk';

export function updateUserThemePreference(
  value: string,
  context: Context
): Record<string, any> {
  const userPrefsKey = "user:preferences";

  const preferences = context.state.get(userPrefsKey, {}) as Record<string, any>;
  preferences["theme"] = value;

  context.state.set(userPrefsKey, preferences);
  console.log(
    `Tool: Updated user preference ${userPrefsKey} to ${JSON.stringify(context.state.get(userPrefsKey))}`
  );

  return {
    status: "success",
    updated_preference: context.state.get(userPrefsKey),
  };
}
```

### Controlling Agent Flow

The `tool_context.actions` attribute holds an EventActions object. Modifying attributes allows tools to influence what the agent does after execution.

- **`skip_summarization: bool`** (Default: False): If True, bypasses the LLM call that summarizes the tool's output. Useful when the tool's return value is already user-ready.
- **`transfer_to_agent: str`**: Set to another agent's name to transfer conversation control to that agent.
- **`escalate: bool`** (Default: False): Setting to True signals the current agent cannot handle the request. In a LoopAgent, setting escalate=True terminates the loop.

#### Example

**Python:**
```python
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import ToolContext
from google.genai import types

APP_NAME="customer_support_agent"
USER_ID="user1234"
SESSION_ID="1234"

def check_and_transfer(query: str, tool_context: ToolContext) -> str:
    """Checks if the query requires escalation and transfers if needed."""
    if "urgent" in query.lower():
        print("Tool: Detected urgency, transferring to the support agent.")
        tool_context.actions.transfer_to_agent = "support_agent"
        return "Transferring to the support agent..."
    else:
        return f"Processed query: '{query}'. No further action needed."

escalation_tool = FunctionTool(func=check_and_transfer)

main_agent = Agent(
    model='gemini-2.0-flash',
    name='main_agent',
    instruction="""You are the first point of contact for customer support. Answer general queries. If the user indicates urgency, use the 'escalation_tool' tool.""",
    tools=[escalation_tool]
)

support_agent = Agent(
    model='gemini-2.0-flash',
    name='support_agent',
    instruction="""You are the dedicated support agent. Mention you are a support handler and help the user with their urgent issue."""
)

main_agent.sub_agents = [support_agent]
```

##### Explanation

- Two agents are defined: `main_agent` (initial contact) and `support_agent` (specialized handler)
- The `check_and_transfer` tool examines the user's query
- If "urgent" is detected, the tool accesses `tool_context.actions` and sets `transfer_to_agent` to `support_agent`
- This signals the framework to transfer conversation control to the support agent
- For normal queries without urgency, the tool processes them without triggering a transfer

### Authentication

ToolContext provides mechanisms for tools interacting with authenticated APIs:

- **`auth_response`**: Contains credentials (e.g., a token) if authentication was already handled before the tool was called
- **`request_credential(auth_config: dict)`** (Python) or **`requestCredential(authConfig: AuthConfig)`** (TypeScript): Call if your tool determines authentication is needed but credentials aren't available
- **`get_auth_response()`** (Python) or **`getAuthResponse(authConfig: AuthConfig)`** (TypeScript): Retrieve credentials in a subsequent invocation after `request_credential` was successfully handled

For detailed explanations of authentication flows and configuration, refer to the dedicated [Tool Authentication](https://adk.dev/tools-custom/authentication/) documentation.

### Context-Aware Data Access Methods

These methods provide convenient ways for tools to interact with persistent data:

- **`list_artifacts()`** (Python) or **`listArtifacts()`** (Java/TypeScript): Returns a list of filenames for all artifacts currently stored for the session via the artifact_service
- **`load_artifact(filename: str)`**: Retrieves a specific artifact by its filename. Returns a `google.genai.types.Part` object or None if not found
- **`save_artifact(filename: str, artifact: types.Part)`**: Saves a new version of an artifact. Returns the new version number
- **`search_memory(query: str)`**: Queries the user's long-term memory using the configured memory_service for retrieving relevant information from past interactions

#### Example

**Python:**
```python
from google.adk.tools import ToolContext, FunctionTool
from google.genai import types

def process_document(
    document_name: str, analysis_query: str, tool_context: ToolContext
) -> dict:
    """Analyzes a document using context from memory."""

    # 1. Load the artifact
    print(f"Tool: Attempting to load artifact: {document_name}")
    document_part = tool_context.load_artifact(document_name)

    if not document_part:
        return {"status": "error", "message": f"Document '{document_name}' not found."}

    document_text = document_part.text
    print(f"Tool: Loaded document '{document_name}' ({len(document_text)} chars).")

    # 2. Search memory for related context
    print(f"Tool: Searching memory for context related to: '{analysis_query}'")
    memory_response = tool_context.search_memory(
        f"Context for analyzing document about {analysis_query}"
    )
    memory_context = "\n".join(
        [
            m.events[0].content.parts[0].text
            for m in memory_response.memories
            if m.events and m.events[0].content
        ]
    )
    print(f"Tool: Found memory context: {memory_context[:100]}...")

    # 3. Perform analysis (placeholder)
    analysis_result = f"Analysis of '{document_name}' regarding '{analysis_query}' using memory context: [Placeholder Analysis Result]"
    print("Tool: Performed analysis.")

    # 4. Save the analysis result as a new artifact
    analysis_part = types.Part.from_text(text=analysis_result)
    new_artifact_name = f"analysis_{document_name}"
    version = tool_context.save_artifact(new_artifact_name, analysis_part)
    print(f"Tool: Saved analysis result as '{new_artifact_name}' version {version}.")

    return {
        "status": "success",
        "analysis_artifact": new_artifact_name,
        "version": version,
    }

doc_analysis_tool = FunctionTool(func=process_document)
```

## Defining Effective Tool Functions

*(This section appears in the table of contents but detailed content is truncated in the source)*

## Toolsets: Grouping and Dynamically Providing Tools

*(This section appears in the table of contents but detailed content is truncated in the source)*

### The BaseToolset Interface

### Using Toolsets with Agents

### Example: A Simple Math Toolset

## Related Resources

- [ADK Tools and Integrations](https://adk.dev/integrations/)
- [Function Tools](https://adk.dev/tools-custom/function-tools/)
- [Tool Performance](https://adk.dev/tools-custom/performance/)
- [Action Confirmations](https://adk.dev/tools-custom/confirmation/)
- [MCP Tools](https://adk.dev/tools-custom/mcp-tools/)
- [OpenAPI Tools](https://adk.dev/tools-custom/openapi-tools/)
- [Tool Authentication](https://adk.dev/tools-custom/authentication/)
- [Tool Limitations](https://adk.dev/tools/limitations/)

## Images

- Agent tool call diagram: `https://adk.dev/assets/agent-tool-call.png` (alt: "Agent tool call")
- ADK logo: `https://adk.dev/assets/agent-development-kit.png` (alt: "logo")
