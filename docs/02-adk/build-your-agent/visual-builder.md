> **Source:** https://adk.dev/visual-builder/
> **Fetched:** 2026-05-05

# Visual Builder for agents

Supported in ADK Python v1.18.0 | Experimental

The ADK Visual Builder is a web-based tool that provides a visual workflow design environment for creating and managing ADK agents. It allows you to design, build, and test your agents in a beginner-friendly graphical interface, and includes an AI-powered assistant to help you build agents.

> **Experimental**: The Visual Builder feature is an experimental release. We welcome your [feedback](https://github.com/google/adk-python/issues/new?template=feature_request.md)!

## Get started

The Visual Builder interface is part of the ADK Web tool user interface. Make sure you have ADK library [installed](https://adk.dev/get-started/installation/#python) and then run the ADK Web user interface.

```bash
adk web --port 8000
```

> **Tip:** Run from a code development directory
>
> The Visual Builder tool writes project files to new subdirectories located in the directory where you run the ADK Web tool. Make sure you run this command from a developer directory location where you have write access.

To create an agent with Visual Builder:

1. In top left of the page, select the **+** (plus sign) to start creating an agent.
2. Type a name for your agent application and select **Create**.
3. Edit your agent by doing any of the following:
   - In the left panel, edit agent component values.
   - In the central panel, add new agent components.
   - In the right panel, use prompts to modify the agent or get help.
4. In bottom left corner, select **Save** to save your agent.
5. Interact with your new agent to test it.
6. In top left of the page, select the pencil icon to continue editing your agent.

### Important notes

- **Create agent and save**: When creating an agent, make sure you select **Save** before exiting the editing interface, otherwise your new agent may not be editable.
- **Agent editing**: Edit (pencil icon) for agents is *only* available for agents created with Visual Builder.
- **Add tools**: When adding existing custom Tools to a Visual Builder agent, specify a fully-qualified Python function name.

## Workflow component support

The Visual Builder tool provides a drag-and-drop user interface for constructing agents, as well as an AI-powered development Assistant that can answer questions and edit your agent workflow. The tool supports all the essential components for building an ADK agent workflow, including:

### Agents

- **Root Agent**: The primary controlling agent for a workflow. All other agents in an ADK agent workflow are considered Sub Agents.
- [**LLM Agent**](https://adk.dev/agents/llm-agents/): An agent powered by a generative AI model.
- [**Sequential Agent**](https://adk.dev/agents/workflow-agents/sequential-agents/): A workflow agent that executes a series of sub-agents in a sequence.
- [**Loop Agent**](https://adk.dev/agents/workflow-agents/loop-agents/): A workflow agent that repeatedly executes a sub-agent until a certain condition is met.
- [**Parallel Agent**](https://adk.dev/agents/workflow-agents/parallel-agents/): A workflow agent that executes multiple sub-agents concurrently.

### Tools

- [**Prebuilt tools**](https://adk.dev/integrations/): A limited set of ADK-provided tools can be added to agents.
- [**Custom tools**](https://adk.dev/tools-custom/): You can build and add custom tools to your workflow.

### Components

- [**Callbacks**](https://adk.dev/callbacks/): A flow control component that lets you modify the behavior of agents at the start and end of agent workflow events.

> **Note:** Some advanced ADK features are not supported by Visual Builder due to limitations of the Agent Config feature. For more information, see the Agent Config [Known limitations](https://adk.dev/agents/config/#known-limitations).

## Project code output

The Visual Builder tool generates code in the [Agent Config](https://adk.dev/agents/config/) format, using `.yaml` configuration files for agents and Python code for custom tools. These files are generated in a subfolder of the directory where you ran the ADK Web interface. The following listing shows an example layout for a DiceAgent project:

```
DiceAgent/
    root_agent.yaml    # main agent code
    sub_agent_1.yaml   # sub agents (if any)
    tools/             # tools directory
        __init__.py
        dice_tool.py   # tool code
```

> **Note:** You can edit the generated files in your development environment. However, some changes may not be compatible with Visual Builder.

## Next steps

Using the Visual Builder development Assistant, try building a new agent using this prompt:

```
Help me add a dice roll tool to my current agent.
Use the default model if you need to configure that.
```

Check out more information on the Agent Config code format used by Visual Builder and the available options:

- [Agent Config](https://adk.dev/agents/config/)
- [Agent Config YAML schema](https://adk.dev/api-reference/agentconfig/)

## Images

| Alt Text | URL |
|---|---|
| Visual Agent Builder | https://adk.dev/assets/visual-builder.png |
| Visual Agent Builder start (ADK Web controls to start the Visual Builder tool) | https://adk.dev/assets/visual-builder-start.png |
