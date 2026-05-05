> **Source:** https://adk.dev/get-started/typescript/
> **Fetched:** 2026-05-05

# TypeScript Quickstart for ADK

This guide enables developers to initialize Agent Development Kit for TypeScript.

**Prerequisites:** Node.js 24.13.0+ and npm 11.8.0+.

## Create an agent project

### Configure project and dependencies

Initialize an ES module project with these commands from the `my-agent/` directory:

```bash
cd my-agent/
npm init --yes
npm pkg set type="module"
npm pkg set main="agent.ts"
npm install @google/adk
npm install -D @google/adk-devtools
```

### Define the agent code

Create `agent.ts` with a function tool and LLM agent:

```typescript
import {FunctionTool, LlmAgent} from '@google/adk';
import {z} from 'zod';

const getCurrentTime = new FunctionTool({
  name: 'get_current_time',
  description: 'Returns the current time in a specified city.',
  parameters: z.object({
    city: z.string().describe("The name of the city for which to retrieve the current time."),
  }),
  execute: ({city}) => {
    return {status: 'success', report: `The current time in ${city} is 10:30 AM`};
  },
});

export const rootAgent = new LlmAgent({
  name: 'hello_time_agent',
  model: 'gemini-flash-latest',
  description: 'Tells the current time in a specified city.',
  instruction: `You are a helpful assistant that tells the current time in a city.
                Use the 'getCurrentTime' tool for this purpose.`,
  tools: [getCurrentTime],
});
```

### Set your API key

Create a `.env` file with your Gemini API key:

```bash
echo 'GEMINI_API_KEY="YOUR_API_KEY"' > .env
```

Obtain a key from [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

## Run your agent

### Run with command-line interface

```bash
npx adk run agent.ts
```

![adk-run.png](https://adk.dev/assets/adk-run.png)

### Run with web interface

```bash
npx adk web
```

Launches a web server at http://localhost:8000 with a chat interface.

![adk-web-dev-ui-chat.png](https://adk.dev/assets/adk-web-dev-ui-chat.png)

> **Caution:** ADK Web is not meant for use in production deployments — development/debugging only.

## Next: Build your agent

Explore advanced agent development at [https://adk.dev/tutorials/](https://adk.dev/tutorials/)

---

## Related Documentation Links

- https://adk.dev/tools-custom/function-tools/
- https://adk.dev/agents/models
- https://github.com/google/adk-js

## Images

| Alt Text | URL |
|---|---|
| adk-run.png | https://adk.dev/assets/adk-run.png |
| adk-web-dev-ui-chat.png | https://adk.dev/assets/adk-web-dev-ui-chat.png |
