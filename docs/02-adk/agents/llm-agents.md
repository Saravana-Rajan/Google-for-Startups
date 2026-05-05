> **Source:** https://adk.dev/agents/llm-agents/
> **Fetched:** 2026-05-05

# LLM Agents - Agent Development Kit (ADK) Documentation

## Overview

The `LlmAgent` is a core ADK component that leverages Large Language Models for reasoning, understanding natural language, making decisions, and interacting with tools. Unlike deterministic Workflow Agents, `LlmAgent` behavior is non-deterministic—it dynamically interprets instructions and context to decide how to proceed.

## Key Components

### 1. Agent Identity and Purpose

**Required Parameters:**
- **`name`**: Unique string identifier crucial for multi-agent systems. Choose descriptive names like `customer_support_router`
- **`model`**: LLM identifier (e.g., `"gemini-flash-latest"`) that powers the agent's reasoning
- **`description`** (recommended): Concise summary of capabilities used by other agents for routing decisions

### 2. Instructions (`instruction`)

The instruction parameter is "arguably the most critical for shaping an `LlmAgent`'s behavior." It specifies:

- Core task or goal
- Personality or persona
- Behavioral constraints
- Tool usage guidance
- Output format preferences

**Best Practices:**
- Be clear and specific
- Use Markdown for readability
- Provide few-shot examples
- Guide tool use explicitly

Supports dynamic values via `{var}` syntax, `{artifact.var}` for artifacts, and `{var?}` to ignore missing variables.

### 3. Tools (`tools`)

Tools enable agents to interact with the outside world. They can be:
- Native functions (automatically wrapped in Python)
- `FunctionTool` instances (explicit in Java/TypeScript)
- Other `BaseTool` subclasses
- Other agents via `AgentTool`

The LLM uses function names, descriptions, and parameter schemas to decide when to invoke tools.

## Advanced Configuration

### Fine-Tuning LLM Generation (`generate_content_config`)

Control response generation via parameters like:
- `temperature`: Controls randomness (0.2 for deterministic output)
- `max_output_tokens`: Response length limit
- `top_p`, `top_k`: Sampling parameters
- `safety_settings`: Content filtering rules

### Structuring Data

**`input_schema`**: Defines expected input structure. If set, user messages must conform to this schema.

**`output_schema`**: Enforces JSON output conforming to specified structure. **Warning**: Using `output_schema` with `tools` is only supported by specific models like Gemini 3.0.

**`output_key`**: Stores agent's final response text in session state under specified key for passing results between components.

### Managing Context (`include_contents`)

- `'default'`: Agent receives relevant conversation history
- `'none'`: Agent receives no prior contents, operates on current instruction only

### Planner

Enables multi-step reasoning:

**`BuiltInPlanner`**: Leverages model's built-in planning (e.g., Gemini's thinking feature)
- `thinking_budget`: Number of thinking tokens
- `include_thoughts`: Include reasoning in response

**`PlanReActPlanner`**: Instructs model to structure output with planning, action execution, and reasoning phases. Useful for models without native thinking features.

### Code Execution (`code_executor`)

Provide a `BaseCodeExecutor` instance to allow agents to execute code blocks in LLM responses.

## Code Examples

### Python Agent with Tools

```python
def get_capital_city(country: str) -> str:
    """Retrieves the capital city for a given country."""
    capitals = {"france": "Paris", "japan": "Tokyo", "canada": "Ottawa"}
    return capitals.get(country.lower(), f"Sorry, I don't know the capital of {country}.")

capital_agent = LlmAgent(
    model="gemini-flash-latest",
    name="capital_agent",
    description="Answers user questions about the capital city of a given country.",
    instruction="""You are an agent that provides the capital city of a country.
When a user asks for the capital of a country:
1. Identify the country name from the user's query.
2. Use the `get_capital_city` tool to find the capital.
3. Respond clearly to the user, stating the capital city.
Example Query: "What's the capital of {country}?"
Example Response: "The capital of France is Paris." """,
    tools=[get_capital_city]
)
```

### TypeScript Agent with FunctionTool

```typescript
import {z} from 'zod';
import { LlmAgent, FunctionTool } from '@google/adk';

const getCapitalCityParamsSchema = z.object({
    country: z.string().describe('The country to get capital for.'),
});

async function getCapitalCity(params: z.infer<typeof getCapitalCityParamsSchema>): Promise<{ capitalCity: string }> {
  const capitals: Record<string, string> = {
      'france': 'Paris',
      'japan': 'Tokyo',
      'canada': 'Ottawa',
  };
  const result = capitals[params.country.toLowerCase()] ??
      `Sorry, I don't know the capital of ${params.country}.`;
  return {capitalCity: result};
}

const getCapitalCityTool = new FunctionTool({
    name: 'getCapitalCity',
    description: 'Retrieves the capital city for a given country.',
    parameters: getCapitalCityParamsSchema,
    execute: getCapitalCity,
});

const capitalAgent = new LlmAgent({
    model: 'gemini-flash-latest',
    name: 'capitalAgent',
    description: 'Answers user questions about the capital city of a given country.',
    instruction: 'You are an agent that provides the capital city of a country...',
    tools: [getCapitalCityTool],
});
```

### Go Agent with FunctionTool

```go
type getCapitalCityArgs struct {
    Country string `json:"country" jsonschema:"The country to get the capital of."`
}

getCapitalCity := func(ctx tool.Context, args getCapitalCityArgs) (map[string]any, error) {
    capitals := map[string]string{"france": "Paris", "japan": "Tokyo", "canada": "Ottawa"}
    capital, ok := capitals[strings.ToLower(args.Country)]
    if !ok {
        return nil, fmt.Errorf("Sorry, I don't know the capital of %s.", args.Country)
    }
    return map[string]any{"result": capital}, nil
}

capitalTool, err := functiontool.New(
    functiontool.Config{
        Name:        "get_capital_city",
        Description: "Retrieves the capital city for a given country.",
    },
    getCapitalCity,
)

agent, err := llmagent.New(llmagent.Config{
    Name:        "capital_agent",
    Model:       model,
    Description: "Answers user questions about the capital city of a given country.",
    Instruction: "You are an agent that provides the capital city of a country...",
    Tools:       []tool.Tool{capitalTool},
})
```

### Java Agent with FunctionTool

```java
public static Map<String, Object> getCapitalCity(
        @Schema(name = "country", description = "The country to get capital for")
        String country) {
  Map<String, String> countryCapitals = new HashMap<>();
  countryCapitals.put("canada", "Ottawa");
  countryCapitals.put("france", "Paris");
  countryCapitals.put("japan", "Tokyo");

  String result = countryCapitals.getOrDefault(
          country.toLowerCase(), "Sorry, I couldn't find the capital for " + country + ".");
  return Map.of("result", result);
}

FunctionTool capitalTool = FunctionTool.create(experiment.getClass(), "getCapitalCity");
LlmAgent capitalAgent = LlmAgent.builder()
    .model("gemini-flash-latest")
    .name("capital_agent")
    .description("Answers user questions about the capital city of a given country.")
    .instruction("You are an agent that provides the capital city of a country...")
    .tools(capitalTool)
    .build();
```

## Generator Configuration Example

```python
from google.genai import types

agent = LlmAgent(
    # ... other params
    generate_content_config=types.GenerateContentConfig(
        temperature=0.2,  # More deterministic output
        max_output_tokens=250,
        safety_settings=[
            types.SafetySetting(
                category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
            )
        ]
    )
)
```

## Context Inclusion Example

```python
stateless_agent = LlmAgent(
    # ... other params
    include_contents='none'
)
```

## Planner Examples

### BuiltInPlanner with Thinking Config

```python
from google.genai.types import ThinkingConfig
from google.adk.planners import BuiltInPlanner

thinking_config = ThinkingConfig(
    include_thoughts=True,
    thinking_budget=256
)

planner = BuiltInPlanner(thinking_config=thinking_config)

agent = LlmAgent(
    model="gemini-2.5-pro-preview-03-25",
    name="weather_and_time_agent",
    instruction="You are an agent that returns time and weather",
    planner=planner,
    tools=[get_weather, get_current_time]
)
```

### PlanReActPlanner

```python
from google.adk.planners import PlanReActPlanner

my_agent = Agent(
    model="gemini-flash-latest",
    planner=PlanReActPlanner(),
    # ... your tools here
)
```

Output structure includes planning, action, reasoning, and final answer sections.

## Code Execution Example (Python)

```python
from google.adk.code_executors import BuiltInCodeExecutor

code_agent = LlmAgent(
    name="calculator_agent",
    model="gemini-2.0-flash",
    code_executor=BuiltInCodeExecutor(),
    instruction="""You are a calculator agent.
    When given a mathematical expression, write and execute Python code to calculate the result.
    Return only the final numerical result as plain text, without markdown or code blocks.""",
    description="Executes Python code to perform calculations.",
)
```

## Structured Output Example

```python
from pydantic import BaseModel, Field

class CapitalOutput(BaseModel):
    capital: str = Field(description="The capital of the country.")

structured_capital_agent = LlmAgent(
    model="gemini-2.0-flash",
    name="structured_capital_agent",
    instruction="""You are a Capital Information Agent. Given a country, respond ONLY 
with a JSON object containing the capital. Format: {"capital": "capital_name"}""",
    output_schema=CapitalOutput,
    output_key="found_capital"
)
```

## Related Documentation

- [Models for Agents](https://adk.dev/agents/models/)
- [Custom Tools](https://adk.dev/tools-custom/)
- [Multi-Agent Systems](https://adk.dev/agents/multi-agents/)
- [Workflow Agents](https://adk.dev/agents/workflow-agents/)
- [Function Tools Overview](https://adk.dev/tools-custom/function-tools/)
- [Streaming Agents](https://adk.dev/get-started/streaming/)
- [Code Execution Integration](https://adk.dev/integrations/code-execution/)

## Images

No images were included in the provided documentation content.
