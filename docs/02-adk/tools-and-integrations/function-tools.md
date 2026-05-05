> **Source:** https://adk.dev/tools-custom/function-tools/
> **Fetched:** 2026-05-05

# Function Tools - Agent Development Kit (ADK)

## Overview

The Agent Development Kit provides mechanisms for creating custom function tools that extend agent capabilities. This documentation covers function tools, long-running function tools, and agents-as-tools patterns.

## Function Tools

### How It Works

"The ADK framework automatically inspects your Python function's signature—including its name, docstring, parameters, type hints, and default values—to generate a schema."

### Defining Function Signatures

#### Parameters

**Required Parameters:**
Parameters without default values are mandatory. The LLM must provide values when calling the tool.

Example:
```python
def get_weather(city: str, unit: str):
    """
    Retrieves the weather for a city in the specified unit.

    Args:
        city (str): The city name.
        unit (str): The temperature unit, either 'Celsius' or 'Fahrenheit'.
    """
    return {"status": "success", "report": f"Weather for {city} is sunny."}
```

**Optional Parameters:**
Parameters with default values are optional. The LLM can choose whether to provide them.

```python
def search_flights(destination: str, departure_date: str, flexible_days: int = 0):
    """
    Searches for flights.

    Args:
        destination (str): The destination city.
        departure_date (str): The desired departure date.
        flexible_days (int, optional): Number of flexible days for the search. Defaults to 0.
    """
    if flexible_days > 0:
        return {"status": "success", "report": f"Found flexible flights to {destination}."}
    return {"status": "success", "report": f"Found flights to {destination} on {departure_date}."}
```

**Optional with `typing.Optional`:**
```python
from typing import Optional

def create_user_profile(username: str, bio: Optional[str] = None):
    """
    Creates a new user profile.

    Args:
        username (str): The user's unique username.
        bio (str, optional): A short biography for the user. Defaults to None.
    """
    if bio:
        return {"status": "success", "message": f"Profile for {username} created with a bio."}
    return {"status": "success", "message": f"Profile for {username} created."}
```

**Variadic Parameters:**
`*args` and `**kwargs` are ignored by the framework and unavailable to the LLM.

#### Return Type

"The preferred return type for a Function Tool is a **dictionary** in Python, a **Map** or custom **Record or POJO** in Java, or an **object** in TypeScript."

If your function returns a non-dictionary type, the framework wraps it with a single "result" key.

#### Docstrings

Function docstrings serve as the tool description sent to the LLM. Comprehensive docstrings are crucial for proper tool usage.

### Passing Data Between Tools

Use the `temp:` prefix in session state to pass data between sequential tool calls within a single agent turn.

### Best Practices

- **Minimize Parameters:** Fewer parameters reduce complexity
- **Use Simple Data Types:** Prefer primitives over custom classes
- **Meaningful Names:** Choose clear names reflecting purpose and input meaning
- **Parallel Execution:** Design for asynchronous operation when possible

### Stock Price Example (Python)

```python
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

import yfinance as yf

APP_NAME = "stock_app"
USER_ID = "1234"
SESSION_ID = "session1234"

def get_stock_price(symbol: str):
    """
    Retrieves the current stock price for a given symbol.

    Args:
        symbol (str): The stock symbol (e.g., "AAPL", "GOOG").

    Returns:
        float: The current stock price, or None if an error occurs.
    """
    try:
        stock = yf.Ticker(symbol)
        historical_data = stock.history(period="1d")
        if not historical_data.empty:
            current_price = historical_data['Close'].iloc[-1]
            return current_price
        else:
            return None
    except Exception as e:
        print(f"Error retrieving stock price for {symbol}: {e}")
        return None

stock_price_agent = Agent(
    model='gemini-2.0-flash',
    name='stock_agent',
    instruction='You are an agent who retrieves stock prices. If a ticker symbol is provided, fetch the current price. If only a company name is given, first perform a Google search to find the correct ticker symbol before retrieving the stock price. If the provided ticker symbol is invalid or data cannot be retrieved, inform the user that the stock price could not be found.',
    description='This agent specializes in retrieving real-time stock prices. Given a stock ticker symbol (e.g., AAPL, GOOG, MSFT) or the stock name, use the tools and reliable data sources to provide the most up-to-date price.',
    tools=[get_stock_price],
)

async def setup_session_and_runner():
    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
    runner = Runner(agent=stock_price_agent, app_name=APP_NAME, session_service=session_service)
    return session, runner

async def call_agent_async(query):
    content = types.Content(role='user', parts=[types.Part(text=query)])
    session, runner = await setup_session_and_runner()
    events = runner.run_async(user_id=USER_ID, session_id=SESSION_ID, new_message=content)

    async for event in events:
        if event.is_final_response():
            final_response = event.content.parts[0].text
            print("Agent Response: ", final_response)

await call_agent_async("stock price of GOOG")
```

## Long Running Function Tools

### How It Works

Long-running function tools enable agents to initiate time-consuming operations without blocking execution:

1. **Initiation:** LLM calls the tool, function starts the operation
2. **Initial Updates:** Function returns initial result (e.g., operation ID), framework sends to LLM
3. **Continue or Wait:** Agent client queries progress and decides whether to send intermediate or final response
4. **Framework Handling:** ADK manages execution and sends responses to LLM

**Warning:** "Long Running Function Tools are designed to help you start and _manage_ long running tasks as part of your agent workflow, but **_not perform_** the actual, long task."

### Creating the Tool

```python
# 1. Define the long running function
def ask_for_approval(purpose: str, amount: float) -> dict[str, Any]:
    """Ask for approval for the reimbursement."""
    return {
        'status': 'pending',
        'approver': 'Sean Zhou',
        'purpose': purpose,
        'amount': amount,
        'ticket-id': 'approval-ticket-1'
    }

def reimburse(purpose: str, amount: float) -> str:
    """Reimburse the amount of money to the employee."""
    return {'status': 'ok'}

# 2. Wrap the function with LongRunningFunctionTool
long_running_tool = LongRunningFunctionTool(func=ask_for_approval)
```

### TypeScript Example

```typescript
// 1. Define the long-running function
function askForApproval(args: {purpose: string; amount: number}) {
  return {
    "status": "pending",
    "approver": "Sean Zhou",
    "purpose": args.purpose,
    "amount": args.amount,
    "ticket-id": "approval-ticket-1",
  };
}

// 2. Instantiate the LongRunningFunctionTool class
const longRunningTool = new LongRunningFunctionTool({
  name: "ask_for_approval",
  description: "Ask for approval for the reimbursement.",
  parameters: z.object({
    purpose: z.string().describe("The purpose of the reimbursement."),
    amount: z.number().describe("The amount to reimburse."),
  }),
  execute: askForApproval,
});

function reimburse(args: {purpose: string; amount: number}) {
  return {status: "ok"};
}

const reimburseTool = new FunctionTool({
  name: "reimburse",
  description: "Reimburse the amount of money to the employee.",
  parameters: z.object({
    purpose: z.string().describe("The purpose of the reimbursement."),
    amount: z.number().describe("The amount to reimburse."),
  }),
  execute: reimburse,
});

// 3. Use the tool in an Agent
const reimbursementAgent = new LlmAgent({
  model: "gemini-2.5-flash",
  name: "reimbursement_agent",
  instruction: `You are an agent whose job is to handle the reimbursement process for the employees. If the amount is less than $100, you will automatically approve the reimbursement. If the amount is greater than $100, you will ask for approval from the manager. If the manager approves, you will call reimburse() to reimburse the amount to the employee. If the manager rejects, you will inform the employee of the rejection.`,
  tools: [reimburseTool, longRunningTool],
});
```

### Intermediate/Final Result Updates

Agent clients can query long-running operation progress and send intermediate or final responses back to the agent for continued processing.

**Note:** Include the Invocation ID parameter with long-running function responses if using the Resume feature.

## Agent-as-a-Tool

Agents can be wrapped as tools for use by other agents, enabling hierarchical agent compositions and specialized task delegation patterns.

## Supported Versions

- **Python:** ADK v0.1.0+
- **TypeScript:** ADK v0.2.0+
- **Go:** ADK v0.1.0+
- **Java:** ADK v0.1.0+

## Related Resources

- [Tool Performance](https://adk.dev/tools-custom/performance/)
- [Action Confirmations](https://adk.dev/tools-custom/confirmation/)
- [MCP Tools](https://adk.dev/tools-custom/mcp-tools/)
- [OpenAPI Tools](https://adk.dev/tools-custom/openapi-tools/)
- [Tool Authentication](https://adk.dev/tools-custom/authentication/)
- [Tool Limitations](https://adk.dev/tools/limitations/)
