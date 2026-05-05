> **Source:** https://adk.dev/agents/custom-agents/
> **Fetched:** 2026-05-05

# Custom Agents - Agent Development Kit (ADK)

## Introduction: Beyond Predefined Workflows

### What is a Custom Agent?

A Custom Agent is a class inheriting from `BaseAgent` that implements core execution logic within the `_run_async_impl` asynchronous method. This provides complete control over how the agent calls sub-agents, manages state, and handles events.

### Why Use Them?

Standard Workflow Agents cover common orchestration patterns, but Custom Agents are needed for:

- **Conditional Logic:** Executing different sub-agents based on runtime conditions or previous results
- **Complex State Management:** Intricate logic for maintaining state throughout the workflow
- **External Integrations:** Direct calls to external APIs, databases, or custom libraries
- **Dynamic Agent Selection:** Choosing sub-agents based on dynamic evaluation
- **Unique Workflow Patterns:** Orchestration logic beyond sequential, parallel, or loop structures

## Implementing Custom Logic

### Core Method Signatures by Language

**Python:**
```python
async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
```

**TypeScript:**
```typescript
async* runAsyncImpl(ctx: InvocationContext): AsyncGenerator<Event, void, undefined>
```

**Go:**
```go
Run(ctx agent.InvocationContext) iter.Seq2[*session.Event, error]
```

**Java:**
```java
protected Flowable<Event> runAsyncImpl(InvocationContext ctx)
```

### Key Capabilities

1. **Calling Sub-Agents:** Invoke sub-agents using their run methods and yield their events
2. **Managing State:** Read from and write to `ctx.session.state` to pass data between steps
3. **Implementing Control Flow:** Use standard language constructs for sophisticated workflows

## Managing Sub-Agents and State

- **Initialization:** Store sub-agent instances as instance fields/attributes
- **Sub Agents List:** Pass a list of top-level sub-agents to `BaseAgent` constructor for framework awareness
- **State:** Use `ctx.session.state` as the standard communication mechanism between agents

## Design Pattern Example: StoryFlowAgent

This example demonstrates a multi-stage content generation workflow with conditional regeneration based on tone analysis.

### Part 1: Custom Agent Initialization

**Python:**
```python
class StoryFlowAgent(BaseAgent):
    story_generator: LlmAgent
    critic: LlmAgent
    reviser: LlmAgent
    grammar_check: LlmAgent
    tone_check: LlmAgent
    
    loop_agent: LoopAgent
    sequential_agent: SequentialAgent
    
    model_config = {"arbitrary_types_allowed": True}
    
    def __init__(self, name: str, story_generator: LlmAgent, critic: LlmAgent,
                 reviser: LlmAgent, grammar_check: LlmAgent, tone_check: LlmAgent):
        loop_agent = LoopAgent(name="CriticReviserLoop", 
                               sub_agents=[critic, reviser], 
                               max_iterations=2)
        sequential_agent = SequentialAgent(name="PostProcessing", 
                                          sub_agents=[grammar_check, tone_check])
        
        sub_agents_list = [story_generator, loop_agent, sequential_agent]
        
        super().__init__(name=name, story_generator=story_generator, 
                        critic=critic, reviser=reviser, 
                        grammar_check=grammar_check, tone_check=tone_check,
                        loop_agent=loop_agent, sequential_agent=sequential_agent,
                        sub_agents=sub_agents_list)
```

**TypeScript:**
```typescript
class StoryFlowAgent extends BaseAgent {
  private storyGenerator: LlmAgent;
  private critic: LlmAgent;
  private reviser: LlmAgent;
  private grammarCheck: LlmAgent;
  private toneCheck: LlmAgent;
  private loopAgent: LoopAgent;
  private sequentialAgent: SequentialAgent;

  constructor(name: string, storyGenerator: LlmAgent, critic: LlmAgent,
              reviser: LlmAgent, grammarCheck: LlmAgent, toneCheck: LlmAgent) {
    const loopAgent = new LoopAgent({
      name: "CriticReviserLoop",
      subAgents: [critic, reviser],
      maxIterations: 2
    });
    
    const sequentialAgent = new SequentialAgent({
      name: "PostProcessing",
      subAgents: [grammarCheck, toneCheck]
    });
    
    const subAgentsList = [storyGenerator, loopAgent, sequentialAgent];
    
    super({ name, subAgents: subAgentsList });
    
    this.storyGenerator = storyGenerator;
    this.critic = critic;
    this.reviser = reviser;
    this.grammarCheck = grammarCheck;
    this.toneCheck = toneCheck;
    this.loopAgent = loopAgent;
    this.sequentialAgent = sequentialAgent;
  }
}
```

**Go:**
```go
type StoryFlowAgent struct {
    storyGenerator     agent.Agent
    revisionLoopAgent  agent.Agent
    postProcessorAgent agent.Agent
}

func NewStoryFlowAgent(storyGenerator, critic, reviser, 
                      grammarCheck, toneCheck agent.Agent) (agent.Agent, error) {
    loopAgent, err := loopagent.New(loopagent.Config{
        MaxIterations: 2,
        AgentConfig: agent.Config{
            Name:      "CriticReviserLoop",
            SubAgents: []agent.Agent{critic, reviser},
        },
    })
    if err != nil {
        return nil, fmt.Errorf("failed to create loop agent: %w", err)
    }
    
    sequentialAgent, err := sequentialagent.New(sequentialagent.Config{
        AgentConfig: agent.Config{
            Name:      "PostProcessing",
            SubAgents: []agent.Agent{grammarCheck, toneCheck},
        },
    })
    if err != nil {
        return nil, fmt.Errorf("failed to create sequential agent: %w", err)
    }
    
    orchestrator := &StoryFlowAgent{
        storyGenerator:     storyGenerator,
        revisionLoopAgent:  loopAgent,
        postProcessorAgent: sequentialAgent,
    }
    
    return agent.New(agent.Config{
        Name:        "StoryFlowAgent",
        Description: "Orchestrates story generation, critique, revision, and checks.",
        SubAgents:   []agent.Agent{storyGenerator, loopAgent, sequentialAgent},
        Run:         orchestrator.Run,
    })
}
```

**Java:**
```java
private final LlmAgent storyGenerator;
private final LoopAgent loopAgent;
private final SequentialAgent sequentialAgent;

public StoryFlowAgentExample(String name, LlmAgent storyGenerator, 
                             LoopAgent loopAgent, SequentialAgent sequentialAgent) {
  super(name, "Orchestrates story generation, critique, revision, and checks.",
        List.of(storyGenerator, loopAgent, sequentialAgent), null, null);
  
  this.storyGenerator = storyGenerator;
  this.loopAgent = loopAgent;
  this.sequentialAgent = sequentialAgent;
}
```

### Part 2: Defining Custom Execution Logic

**Python:**
```python
@override
async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
    logger.info(f"[{self.name}] Starting story generation workflow.")
    
    # 1. Initial Story Generation
    logger.info(f"[{self.name}] Running StoryGenerator...")
    async for event in self.story_generator.run_async(ctx):
        logger.info(f"[{self.name}] Event from StoryGenerator: {event.model_dump_json(indent=2, exclude_none=True)}")
        yield event
    
    if "current_story" not in ctx.session.state or not ctx.session.state["current_story"]:
        logger.error(f"[{self.name}] Failed to generate initial story. Aborting workflow.")
        return
    
    logger.info(f"[{self.name}] Story state after generator: {ctx.session.state.get('current_story')}")
    
    # 2. Critic-Reviser Loop
    logger.info(f"[{self.name}] Running CriticReviserLoop...")
    async for event in self.loop_agent.run_async(ctx):
        logger.info(f"[{self.name}] Event from CriticReviserLoop: {event.model_dump_json(indent=2, exclude_none=True)}")
        yield event
    
    logger.info(f"[{self.name}] Story state after loop: {ctx.session.state.get('current_story')}")
    
    # 3. Sequential Post-Processing
    logger.info(f"[{self.name}] Running PostProcessing...")
    async for event in self.sequential_agent.run_async(ctx):
        logger.info(f"[{self.name}] Event from PostProcessing: {event.model_dump_json(indent=2, exclude_none=True)}")
        yield event
    
    # 4. Tone-Based Conditional Logic
    tone_check_result = ctx.session.state.get("tone_check_result")
    logger.info(f"[{self.name}] Tone check result: {tone_check_result}")
    
    if tone_check_result == "negative":
        logger.info(f"[{self.name}] Tone is negative. Regenerating story...")
        async for event in self.story_generator.run_async(ctx):
            logger.info(f"[{self.name}] Event from StoryGenerator (Regen): {event.model_dump_json(indent=2, exclude_none=True)}")
            yield event
    else:
        logger.info(f"[{self.name}] Tone is not negative. Keeping current story.")
    
    logger.info(f"[{self.name}] Workflow finished.")
```

**TypeScript:**
```typescript
async* runLiveImpl(ctx: InvocationContext): AsyncGenerator<Event, void, undefined> {
  yield* this.runAsyncImpl(ctx);
}

async* runAsyncImpl(ctx: InvocationContext): AsyncGenerator<Event, void, undefined> {
  console.log(`[${this.name}] Starting story generation workflow.`);
  
  // 1. Initial Story Generation
  console.log(`[${this.name}] Running StoryGenerator...`);
  for await (const event of this.storyGenerator.runAsync(ctx)) {
    console.log(`[${this.name}] Event from StoryGenerator: ${JSON.stringify(event, null, 2)}`);
    yield event;
  }
  
  if (!ctx.session.state["current_story"]) {
    console.error(`[${this.name}] Failed to generate initial story. Aborting workflow.`);
    return;
  }
  console.log(`[${this.name}] Story state after generator: ${ctx.session.state['current_story']}`);
  
  // 2. Critic-Reviser Loop
  console.log(`[${this.name}] Running CriticReviserLoop...`);
  for await (const event of this.loopAgent.runAsync(ctx)) {
    console.log(`[${this.name}] Event from CriticReviserLoop: ${JSON.stringify(event, null, 2)}`);
    yield event;
  }
  console.log(`[${this.name}] Story state after loop: ${ctx.session.state['current_story']}`);
  
  // 3. Sequential Post-Processing
  console.log(`[${this.name}] Running PostProcessing...`);
  for await (const event of this.sequentialAgent.runAsync(ctx)) {
    console.log(`[${this.name}] Event from PostProcessing: ${JSON.stringify(event, null, 2)}`);
    yield event;
  }
  
  // 4. Tone-Based Conditional Logic
  const toneCheckResult = ctx.session.state["tone_check_result"] as string;
  console.log(`[${this.name}] Tone check result: ${toneCheckResult}`);
  
  if (toneCheckResult === "negative") {
    console.log(`[${this.name}] Tone is negative. Regenerating story...`);
    for await (const event of this.storyGenerator.runAsync(ctx)) {
      console.log(`[${this.name}] Event from StoryGenerator (Regen): ${JSON.stringify(event, null, 2)}`);
      yield event;
    }
  } else {
    console.log(`[${this.name}] Tone is not negative. Keeping current story.`);
  }
  
  console.log(`[${this.name}] Workflow finished.`);
}
```

**Go:**
```go
func (s *StoryFlowAgent) Run(ctx agent.InvocationContext) iter.Seq2[*session.Event, error] {
    return func(yield func(*session.Event, error) bool) {
        // Stage 1: Initial Story Generation
        for event, err := range s.storyGenerator.Run(ctx) {
            if err != nil {
                yield(nil, fmt.Errorf("story generator failed: %w", err))
                return
            }
            if !yield(event, nil) {
                return
            }
        }
        
        currentStory, err := ctx.Session().State().Get("current_story")
        if err != nil || currentStory == "" {
            log.Println("Failed to generate initial story. Aborting workflow.")
            return
        }
        
        // Stage 2: Critic-Reviser Loop
        for event, err := range s.revisionLoopAgent.Run(ctx) {
            if err != nil {
                yield(nil, fmt.Errorf("loop agent failed: %w", err))
                return
            }
            if !yield(event, nil) {
                return
            }
        }
        
        // Stage 3: Post-Processing
        for event, err := range s.postProcessorAgent.Run(ctx) {
            if err != nil {
                yield(nil, fmt.Errorf("sequential agent failed: %w", err))
                return
            }
            if !yield(event, nil) {
                return
            }
        }
        
        // Stage 4: Conditional Regeneration
        toneResult, err := ctx.Session().State().Get("tone_check_result")
        if err != nil {
            log.Printf("Could not read tone_check_result from state: %v. Assuming tone is not negative.", err)
            return
        }
        
        if tone, ok := toneResult.(string); ok && tone == "negative" {
            log.Println("Tone is negative. Regenerating story...")
            for event, err := range s.storyGenerator.Run(ctx) {
                if err != nil {
                    yield(nil, fmt.Errorf("story regeneration failed: %w", err))
                    return
                }
                if !yield(event, nil) {
                    return
                }
            }
        } else {
            log.Println("Tone is not negative. Keeping current story.")
        }
    }
}
```

**Java:**
```java
@Override
protected Flowable<Event> runAsyncImpl(InvocationContext invocationContext) {
  logger.log(Level.INFO, () -> String.format("[%s] Starting story generation workflow.", name()));
  
  // Stage 1. Initial Story Generation
  Flowable<Event> storyGenFlow = runStage(storyGenerator, invocationContext, "StoryGenerator");
  
  // Stage 2: Critic-Reviser Loop
  Flowable<Event> criticReviserFlow = Flowable.defer(() -> {
    if (!isStoryGenerated(invocationContext)) {
      logger.log(Level.SEVERE, () ->
          String.format("[%s] Failed to generate initial story. Aborting after StoryGenerator.", name()));
      return Flowable.empty();
    }
    logger.log(Level.INFO, () ->
        String.format("[%s] Story state after generator: %s", name(), 
        invocationContext.session().state().get("current_story")));
    return runStage(loopAgent, invocationContext, "CriticReviserLoop");
  });
  
  // Stage 3: Post-Processing
  Flowable<Event> postProcessingFlow = Flowable.defer(() -> {
    logger.log(Level.INFO, () ->
        String.format("[%s] Story state after loop: %s", name(),
        invocationContext.session().state().get("current_story")));
    return runStage(sequentialAgent, invocationContext, "PostProcessing");
  });
  
  // Stage 4: Conditional Regeneration
  Flowable<Event> conditionalRegenFlow = Flowable.defer(() -> {
    String toneCheckResult = (String) invocationContext.session().state().get("tone_check_result");
    logger.log(Level.INFO, () -> String.format("[%s] Tone check result: %s", name(), toneCheckResult));
    
    if ("negative".equalsIgnoreCase(toneCheckResult)) {
      logger.log(Level.INFO, () ->
          String.format("[%s] Tone is negative. Regenerating story...", name()));
      return runStage(storyGenerator, invocationContext, "StoryGenerator (Regen)");
    } else {
      logger.log(Level.INFO, () ->
          String.format("[%s] Tone is not negative. Keeping current story.", name()));
      return Flowable.empty();
    }
  });
  
  return Flowable.concatArray(storyGenFlow, criticReviserFlow, postProcessingFlow, conditionalRegenFlow)
      .doOnComplete(() -> logger.log(Level.INFO, () -> String.format("[%s] Workflow finished.", name())));
}

private Flowable<Event> runStage(BaseAgent agentToRun, InvocationContext ctx, String stageName) {
  logger.log(Level.INFO, () -> String.format("[%s] Running %s...", name(), stageName));
  return agentToRun.runAsync(ctx)
      .doOnNext(event ->
          logger.log(Level.INFO, () ->
              String.format("[%s] Event from %s: %s", name(), stageName, event.toJson())))
      .doOnError(err ->
          logger.log(Level.SEVERE, String.format("[%s] Error in %s", name(), stageName), err))
      .doOnComplete(() ->
          logger.log(Level.INFO, () ->
              String.format("[%s] %s finished.", name(), stageName)));
}
```

### Part 3: Defining LLM Sub-Agents

The documentation notes that the `{var}` syntax in instructions is a placeholder automatically replaced by the ADK framework with values from `session.state['var']` before sending to the LLM.

**Python:**
```python
GEMINI_2_FLASH = "gemini-flash-latest"

story_generator = LlmAgent(
    name="StoryGenerator",
    model=GEMINI_2_FLASH,
    instruction="""You are a story writer. Write a short story (around 100 words), on the following topic: {topic}""",
    input_schema=None,
    output_key="current_story"
)

critic = LlmAgent(
    name="Critic",
    model=GEMINI_2_FLASH,
    instruction="""You are a story critic. Review the story provided: {{current_story}}. Provide 1-2 sentences of constructive criticism on how to improve it. Focus on plot or character.""",
    input_schema=None,
    output_key="criticism"
)

reviser = LlmAgent(
    name="Reviser",
    model=GEMINI_2_FLASH,
    instruction="""You are a story reviser. Revise the story provided: {{current_story}}, based on the criticism in {{criticism}}. Output only the revised story.""",
    input_schema=None,
    output_key="current_story"
)

grammar_check = LlmAgent(
    name="GrammarCheck",
    model=GEMINI_2_FLASH,
    instruction="""You are a grammar checker. Check the grammar of the story provided: {current_story}. Output only the suggested corrections as a list, or output 'Grammar is good!' if there are no errors.""",
    input_schema=None,
    output_key="grammar_suggestions"
)

tone_check = LlmAgent(
    name="ToneCheck",
    model=GEMINI_2_FLASH,
    instruction="""You are a tone analyzer. Analyze the tone of the story provided: {current_story}. Output only one word: 'positive' if the tone is generally positive, 'negative' if the tone is generally negative, or 'neutral' otherwise.""",
    input_schema=None,
    output_key="tone_check_result"
)
```

**TypeScript:**
```typescript
const storyGenerator = new LlmAgent({
    name: "StoryGenerator",
    model: GEMINI_MODEL,
    instruction: `You are a story writer. Write a short story (around 100 words), on the following topic: {topic}`,
    outputKey: "current_story"
});

const critic = new LlmAgent({
    name: "Critic",
    model: GEMINI_MODEL,
    instruction: `You are a story critic. Review the story provided: {{current_story}}. Provide 1-2 sentences of constructive criticism on how to improve it. Focus on plot or character.`,
    outputKey: "criticism"
});

const reviser = new LlmAgent({
    name: "Reviser",
    model: GEMINI_MODEL,
    instruction: `You are a story reviser. Revise the story provided: {{current_story}}, based on the criticism in {{criticism}}. Output only the revised story.`,
    outputKey: "current_story"
});

const grammarCheck = new LlmAgent({
    name: "GrammarCheck",
    model: GEMINI_MODEL,
    instruction: `You are a grammar checker. Check the grammar of the story provided: {current_story}. Output only the suggested corrections as a list, or output 'Grammar is good!' if there are no errors.`,
    outputKey: "grammar_suggestions"
});

const toneCheck = new LlmAgent({
    name: "ToneCheck",
    model: GEMINI_MODEL,
    instruction: `You are a tone analyzer. Analyze the tone of the story provided: {current_story}. Output only one word: 'positive' if the tone is generally positive, 'negative' if the tone is generally negative, or 'neutral' otherwise.`,
    outputKey: "tone_check_result"
});
```

**Go:**
```go
storyGenerator, err := llmagent.New(llmagent.Config{
    Name:        "StoryGenerator",
    Model:       model,
    Description: "Generates the initial story.",
    Instruction: "You are a story writer. Write a short story (around 100 words) about a cat, based on the topic: {topic}",
    OutputKey:   "current_story"
})
if err != nil {
    log.Fatalf("Failed to create StoryGenerator agent: %v", err)
}

critic, err := llmagent.New(llmagent.Config{
    Name:        "Critic",
    Model:       model,
    Description: "Critiques the story.",
    Instruction: "You are a story critic. Review the story: {current_story}. Provide 1-2 sentences of constructive criticism on how to improve it. Focus on plot or character.",
    OutputKey:   "criticism"
})
if err != nil {
    log.Fatalf("Failed to create Critic agent: %v", err)
}

reviser, err := llmagent.New(llmagent.Config{
    Name:        "Reviser",
    Model:       model,
    Description: "Revises the story based on criticism.",
    Instruction: "You are a story reviser. Revise the story: {current_story}, based on the criticism: {criticism}. Output only the revised story.",
    OutputKey:   "current_story"
})
if err != nil {
    log.Fatalf("Failed to create Reviser agent: %v", err)
}

grammarCheck, err := llmagent.New(llmagent.Config{
    Name:        "GrammarCheck",
    Model:       model,
    Description: "Checks grammar and suggests corrections.",
    Instruction: "You are a grammar checker. Check the grammar of the story: {current_story}. Output only the suggested corrections as a list, or output 'Grammar is good!' if there are no errors.",
    OutputKey:   "grammar_suggestions"
})
if err != nil {
    log.Fatalf("Failed to create GrammarCheck agent: %v", err)
}

toneCheck, err := llmagent.New(llmagent.Config{
    Name:        "ToneCheck",
    Model:       model,
    Description: "Analyzes the tone of the story.",
    Instruction: "You are a tone analyzer. Analyze the tone of the story: {current_story}. Output only one word: 'positive' if the tone is generally positive, 'negative' if the tone is generally negative, or 'neutral' otherwise.",
    OutputKey:   "tone_check_result"
})
if err != nil {
    log.Fatalf("Failed to create ToneCheck agent: %v", err)
}
```

**Java:**
```java
LlmAgent storyGenerator = LlmAgent.builder()
    .name("StoryGenerator")
    .model(MODEL_NAME)
    .description("Generates the initial story.")
    .instruction("You are a story writer. Write a short story (around 100 words) about a cat, based on the topic: {topic}")
    .inputSchema(null)
    .outputKey("current_story")
    .build();

LlmAgent critic = LlmAgent.builder()
    .name("Critic")
    .model(MODEL_NAME)
    .description("Critiques the story.")
    .instruction("You are a story critic. Review the story: {current_story}. Provide 1-2 sentences of constructive criticism on how to improve it. Focus on plot or character.")
    .inputSchema(null)
    .outputKey("criticism")
    .build();

LlmAgent reviser = LlmAgent.builder()
    .name("Reviser")
    .model(MODEL_NAME)
    .description("Revises the story based on criticism.")
    .instruction("You are a story reviser. Revise the story: {current_story}, based on the criticism: {criticism}. Output only the revised story.")
    .inputSchema(null)
    .outputKey("current_story")
    .build();

LlmAgent grammarCheck = LlmAgent.builder()
    .name("GrammarCheck")
    .model(MODEL_NAME)
    .description("Checks grammar and suggests corrections.")
    .instruction("You are a grammar checker. Check the grammar of the story: {current_story}. Output only the suggested corrections as a list, or output 'Grammar is good!' if there are no errors.")
    .outputKey("grammar_suggestions")
    .build();

LlmAgent toneCheck = LlmAgent.builder()
    .name("ToneCheck")
    .model(MODEL_NAME)
    .description("Analyzes the tone of the story.")
    .instruction("You are a tone analyzer. Analyze the tone of the story: {current_story}. Output only one word: 'positive' if the tone is generally positive, 'negative' if the tone is generally negative, or 'neutral' otherwise.")
    .outputKey("tone_check_result")
    .build();

LoopAgent loopAgent = LoopAgent.builder()
    .name("CriticReviserLoop")
    .description("Iteratively critiques and revises the story.")
    .subAgents(critic, reviser)
    .maxIterations(2)
    .build();

SequentialAgent sequentialAgent = SequentialAgent.builder()
    .name("PostProcessing")
    .description("Performs grammar and tone checks sequentially.")
    .subAgents(grammarCheck, toneCheck)
    .build();
```

### Part 4: Instantiating and Running

**Python:**
```python
story_flow_agent = StoryFlowAgent(
    name="StoryFlowAgent",
    story_generator=story_generator,
    critic=critic,
    reviser=reviser,
    grammar_check=grammar_check,
    tone_check=tone_check
)

INITIAL_STATE = {"topic": "a brave kitten exploring a haunted house"}

async def setup_session_and_runner():
    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, 
                                                   session_id=SESSION_ID, state=INITIAL_STATE)
    logger.info(f"Initial session state: {session.state}")
    runner = Runner(agent=story_flow_agent, app_name=APP_NAME, session_service=session_service)
    return session_service, runner

async def call_agent_async(user_input_topic: str):
    session_service, runner = await setup_session_and_runner()
    current_session = session_service.sessions[APP_NAME][USER_ID][SESSION_ID]
    current_session.state["topic"] = user_input_topic
    logger.info(f"Updated session state topic to: {user_input_topic}")
    
    content = types.Content(role='user', parts=[types.Part(text=f"Generate a story about the preset topic.")])
    events = runner.run_async(user_id=USER_ID, session_id=SESSION_ID, new_message=content)
    
    final_response = "No final response captured."
    async for event in events:
        if event.is_final_response() and event.content and event.content.parts:
            logger.info(f"Potential final response from [{event.author}]: {event.content.parts[0].text}")
            final_response = event.content.parts[0].text
    
    print("\n--- Agent Interaction Result ---")
    print("Agent Final Response: ", final_response)
    
    final_session = await session_service.get_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
    print("Final Session State:")
    import json
    print(json.dumps(final_session.state, indent=2))
    print("-------------------------------\n")

await call_agent_async("a lonely robot finding a friend in a junkyard")
```

**TypeScript:**
```typescript
const storyFlowAgent = new StoryFlowAgent("StoryFlowAgent", storyGenerator, 
                                          critic, reviser, grammarCheck, toneCheck);

const INITIAL_STATE = { "topic": "a brave kitten exploring a haunted house" };

async function setupRunnerAndSession() {
  const runner = new InMemoryRunner({
    agent: storyFlowAgent,
    appName: APP_NAME
  });
  const session = await runner.sessionService.createSession({
    appName: APP_NAME,
    userId: USER_ID,
    sessionId: SESSION_ID,
    state: INITIAL_STATE
  });
  console.log(`Initial session state: ${JSON.stringify(session.state, null, 2)}`);
  return runner;
}

async function callAgent(runner: InMemoryRunner, userInputTopic: string) {
  const currentSession = await runner.sessionService.getSession({
    appName: APP_NAME,
    userId: USER_ID,
    sessionId: SESSION_ID
  });
  
  if (!currentSession) return;
  
  currentSession.state["topic"] = userInputTopic;
  console.log(`Updated session state topic to: ${userInputTopic}`);
  
  let finalResponse = "No final response captured.";
  for await (const event of runner.runAsync({
    userId: USER_ID,
    sessionId: SESSION_ID,
    newMessage: createUserContent(`Generate a story about: ${userInputTopic}`)
  })) {
    if (isFinalResponse(event) && event.content?.parts?.length) {
      console.log(`Potential final response from [${event.author}]: ${event.content.parts.map(part => part.text ?? '').join('')}`);
      finalResponse = event.content.parts.map(part => part.text ?? '').join('');
    }
  }
  
  const finalSession = await runner.sessionService.getSession({
    appName: APP_NAME,
    userId: USER_ID,
    sessionId: SESSION_ID
  });
  
  console.log("\n--- Agent Interaction Result ---");
  console.log("Agent Final Response: ", finalResponse);
  console.log("Final Session State:");
  console.log(JSON.stringify(finalSession?.state, null, 2));
  console.log("-------------------------------\n");
}

async function main() {
  const runner = await setupRunnerAndSession();
  await callAgent(runner, "a lonely robot finding a friend in a junkyard");
}

main();
```

**Go:**
```go
storyFlowAgent, err := NewStoryFlowAgent(storyGenerator, critic, reviser, 
                                         grammarCheck, toneCheck)
if err != nil {
    log.Fatalf("Failed to create story flow agent: %v", err)
}

sessionService := session.InMemoryService()
initialState := map[string]any{
    "topic": "a brave kitten exploring a haunted house",
}
sessionInstance, err := sessionService.Create(ctx, &session.CreateRequest{
    AppName: appName,
    UserID:  userID,
    State:   initialState,
})
if err != nil {
    log.Fatalf("Failed to create session: %v", err)
}

userTopic := "a lonely robot finding a friend in a junkyard"

r, err := runner.New(runner.Config{
    AppName:        appName,
    Agent:          storyFlowAgent,
    SessionService: sessionService,
})
if err != nil {
    log.Fatalf("Failed to create runner: %v", err)
}

input := genai.NewContentFromText("Generate a story about: "+userTopic, genai.RoleUser)
events := r.Run(ctx, userID, sessionInstance.Session.ID(), input, agent.RunConfig{
    StreamingMode: agent.StreamingModeSSE,
})

var finalResponse string
for event, err := range events {
    if err != nil {
        log.Fatalf("An error occurred during agent execution: %v", err)
    }
    
    for _, part := range event.Content.Parts {
        finalResponse += part.Text
    }
}

fmt.Println("\n--- Agent Interaction Result ---")
fmt.Println("Agent Final Response: " + finalResponse)

finalSession, err := sessionService.Get(ctx, &session.GetRequest{
    UserID:    userID,
    AppName:   appName,
    SessionID: sessionInstance.Session.ID(),
})

if err != nil {
    log.Fatalf("Failed to retrieve final session: %v", err)
}

fmt.Println("Final Session State:", finalSession.Session.State())
```

**Java:**
```java
public static void runAgent(StoryFlowAgentExample agent, String userTopic) {
  InMemoryRunner runner = new InMemoryRunner(agent);
  
  Map<String, Object> initialState = new HashMap<>();
  initialState.put("topic", "a brave kitten exploring a haunted house");
  
  Session session = runner.sessionService()
      .createSession(APP_NAME, USER_ID, new ConcurrentHashMap<>(initialState), SESSION_ID)
      .blockingGet();
  logger.log(Level.INFO, () -> String.format("Initial session state: %s", session.state()));
  
  session.state().put("topic", userTopic);
  logger.log(Level.INFO, () -> String.format("Updated session state topic to: %s", userTopic));
  
  Content userMessage = Content.fromParts(Part.fromText("Generate a story about: " + userTopic));
  Flowable<Event> eventStream = runner.runAsync(USER_ID, session.id(), userMessage);
  
  final String[] finalResponse = {"No final response captured."};
  eventStream.blockingForEach(event -> {
    if (event.finalResponse() && event.content().isPresent()) {
      String author = event.author() != null ? event.author() : "UNKNOWN_AUTHOR";
      Optional<String> textOpt = event.content()
          .flatMap(Content::parts)
          .filter(parts -> !parts.isEmpty())
          .map(parts -> parts.get(0).text().orElse(""));
      
      logger.log(Level.INFO, () ->
          String.format("Potential final response from [%s]: %s", author, textOpt.orElse("N/A")));
      textOpt.ifPresent(text -> finalResponse[0] = text);
    }
  });
  
  System.out.println("\n--- Agent Interaction Result ---");
  System.out.println("Agent Final Response: " + finalResponse[0]);
  
  Session finalSession = runner.sessionService()
      .getSession(APP_NAME, USER_ID, SESSION_ID, Optional.empty())
      .blockingGet();
  
  assert finalSession != null;
  System.out.println("Final Session State:" + finalSession.state());
  System.out.println("-------------------------------\n");
}
```

## Images

- ![Diagram showing custom agent flow architecture](https://adk.dev/assets/custom-agent-flow.png)
- ![Agent Development Kit logo](https://adk.dev/assets/agent-development-kit.png)

## Key Takeaways

Custom agents provide maximum flexibility by allowing you to "define arbitrary orchestration logic" beyond predefined workflow patterns. The StoryFlowAgent example illustrates conditional logic that regenerates content based on analysis results—functionality not available in standard agents. Use session state as the bridge for data passing between orchestrated sub-agents.
