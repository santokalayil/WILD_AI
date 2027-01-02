# Knowledge Base Index

## ai-use-cases

How people are using AI in unusual ways.

| Article | Summary | Updated |
|---|---|---|
| [Patterns in Wild AI Use](ai-use-cases/patterns-and-ideas.md) | Recurring patterns and ideas to try | 2026-12-21 |
| [Amateur Science with AI](ai-use-cases/amateur-science-with-ai.md) | Planet and dwarf planet candidates found by non-specialists | 2026-12-21 |
| [AI Discovery at Scale](ai-use-cases/ai-discovery-at-scale.md) | Agent-made biology conjectures, maths claims, a productivity trial | 2026-12-21 |
| [Claude Stories](ai-use-cases/claude-everyday-stories.md) | Unverified digest: home, work, family, history | 2026-12-21 |
| [ChatGPT Astra and Skydive Stories](ai-use-cases/chatgpt-astra-stories.md) | Unverified digest: multimodal, 3D, computer control | 2026-12-21 |
| [Agent Safety Lessons](ai-use-cases/agent-safety-lessons.md) | Incidents and precautions | 2026-12-21 |
| [Testing a Viral Claim: Unshredding](ai-use-cases/testing-the-shredder-claim.md) | A public test of the shredded-document claim | 2026-12-21 |
| [AI and Old Texts](ai-use-cases/ai-and-ancient-texts.md) | AI as a search aid for a Babylonian epic | 2026-12-21 |

## agent-building

Notes from building and running agents with forms, tracing and middleware.

| Article | Summary | Updated |
|---|---|---|
| [A2UI: Showing UI from an Agent](agent-building/a2ui-for-agents.md) | The A2UI message loop, how a model writes it, and the state rules that mattered | 2026-12-30 |
| [Locking an Answered A2UI Form](agent-building/a2ui-locking-answered-forms.md) | Why 1.0 cannot lock a form from the agent, what upstream says, and the browser lock | 2026-12-25 |
| [A2UI Widgets Follow the System Colour Scheme](agent-building/a2ui-widgets-follow-the-system-colour-scheme.md) | Why widgets turn dark on a light page in a dark system, the one-line fix, and how to reproduce it | 2026-12-29 |
| [AG-UI Compared With Our Own Stream](agent-building/ag-ui-versus-our-stream.md) | [Outdated: we have moved to AG-UI] What AG-UI offers with LangGraph (from its documentation, not run), a side-by-side table with our six events, what it would cost, what we have not checked, and my reading of when it would pay | 2026-12-30 |
| [Where AG-UI, A2UI, A2A and MCP Sit](agent-building/agent-protocol-map.md) | The four protocols as links and a payload, not a chain; which we use; AG-UI and A2A side by side on pausing for input and on status updates; how A2UI travels inside each, including AG-UI without CopilotKit | 2026-12-30 |
| [Moving Our Agent to AG-UI: Versions and Step Log](agent-building/moving-to-ag-ui.md) | Latest versions checked, what the libraries cover, the v0.9 default in the A2UI middleware, each step of the move, and what typed text does while a question is open | 2026-12-30 |
| [Trying the Official ag-ui-langgraph on Our Agent](agent-building/ag-ui-langgraph-spike.md) | We ran ag-ui-langgraph 0.2.0 over our real Deep Agent with a scripted model: it fails to start as is, works after two patches, and leaves out status lines, A2UI as activity events, cancel and id checks. Recommendation: keep our translator for now. | 2026-12-30 |
| [OpenUI Against A2UI](agent-building/openui-versus-a2ui.md) | What OpenUI is, what it would replace in our stack, its maker's benchmark with the numbers and my arithmetic, the caveats, and what we have not checked | 2026-12-29 |
| [Streaming an Agent Turn](agent-building/streaming-agent-turns.md) | What LangGraph, Deep Agents, A2A and A2UI say about streaming, what we built, the timings and word bursts, why three widgets appear at once and the fade-in setting, the retry fix, the Thinking… progress status, why the real steps flashed and the step list that fixes it (model-step lines only flash), and progress lines that come from the tool (its label, a detail from its arguments, what it reports) with the measured limit | 2026-12-30 |
| [Showing the Model's Reasoning in the Chat](agent-building/live-reasoning-in-the-chat.md) | Why Chat Completions gives no reasoning text, the Responses route and the one request form that returns a summary, that it arrives as a half-second burst before the answer, the event pipeline we built, what LangSmith holds for reasoning, tools and sub-agents, and the planned inline progress setting | 2026-12-30 |
| [Who Says What: Telling Sub-Agent Runs Apart](agent-building/who-says-what-sub-agent-runs.md) | How a sub-agent run is told apart in LangGraph's stream (the last part of the namespace and the agent name in the metadata), the AG-UI sub-agent events that already exist, why each writer keeps its own open message, reasoning block and step, what the page shows and why, and how two runs of one sub-agent are numbered and tied to the question each was asked | 2026-12-30 |
| [Tool Calls in the Chat](agent-building/tool-calls-in-the-chat.md) | How the agent tells the page about each tool call (name, arguments, result, and the run that made it) with AG-UI's own events, the two switches that turn it or only the results off, the client rules that shaped it, and how the page lists the calls | 2026-12-30 |
| [Asking the User with Forms](agent-building/asking-the-user-with-forms.md) | A form built in code plus LangGraph interrupt, with the gotchas | 2026-12-28 |
| [LangSmith Ids and Metadata](agent-building/langsmith-ids-and-metadata.md) | Which id goes where, and what checkpoints keep | 2026-12-25 |
| [Deep Agents Middleware Notes](agent-building/deep-agents-middleware-notes.md) | The hooks, skipping a model call, and the async gotcha | 2026-12-25 |
| [The ask-* Stack: Decisions and Reasons](agent-building/ask-stack-decisions.md) | Ports and the rules that belong in them, separate agent server, web-first, typed text skips open questions, diagrams and tabs kept separate, operational notes | 2027-01-02 |
| [A2UI Versions and Renderers: What Runs Where](agent-building/a2ui-versions-and-renderers.md) | Which renderer speaks which A2UI version, and why React Native is not ready for v1.0 | 2026-12-28 |
| [Run, Trace, Turn, Thread, Task: One Vocabulary](agent-building/run-trace-turn-thread-vocabulary.md) | LangSmith, LangGraph and A2A words side by side, with the edge cases | 2026-12-25 |
| [Building Your Own A2UI Widgets: Charts, Tables, Stat Cards and a Dropdown](agent-building/own-a2ui-widgets.md) | Why the basic catalog is not enough, the page and agent pattern, the gotchas, and where coloured text can come from | 2026-12-29 |
| [Evaluating CopilotKit's Generative UI](agent-building/copilotkit-generative-ui-evaluation.md) | What its 69-component catalog offers, what it requires, and why we did not adopt it | 2026-12-30 |
| [Asking with Choices: Who Decides the Widget](agent-building/asking-with-choices-and-capabilities.md) | Claude's question tool, A2UI's ChoicePicker, and how our code picks buttons, dropdown, chips or a text box from the data, the page and a config file | 2026-12-28 |
| [A2UI Custom Catalogs in Practice: Slim Catalogs, Capabilities and Three Caveats](agent-building/a2ui-slim-catalogs-and-capabilities.md) | Why sending the whole catalog inline failed, and the documented slim-catalog route | 2026-12-28 |
| [ask-agent Cost: Prompt Caching and What We Changed](agent-building/ask-agent-cost-and-prompt-caching.md) | How the provider's prompt cache works, what a turn costs, and the changes that cut the start from 8921 to 3861 tokens (and one that backfired) | 2026-12-29 |
| [Widgets Instead of Text: Why the Model Typed Tables and Drew ASCII](agent-building/widgets-instead-of-text.md) | Tables need remark-gfm, the "never invent numbers" wording made the model fall back to text, and one rule to use the widget that fits | 2027-01-02 |
| [ask-ui: A Side Rail for Wide Screens and a Settings Tab](agent-building/ask-ui-side-rail-and-settings.md) | Why the bottom dock wasted a wide screen, the rail from 900 px with a layout setting, the numbers at three widths, and how a phone is kept safe | 2027-01-02 |
| [The Spark Mark: Choosing an Icon for an AI Chat](agent-building/the-spark-mark-and-ai-icons.md) | What the search says about the sparkle and the brain, the Gemini lookalike concern, the options we drew, and the hidden-chat gradient gotcha | 2027-01-02 |
| [ask-ui and ask-agent: Offline Eval Scenarios (Seed for a Dataset)](agent-building/ask-ui-offline-eval-scenarios.md) | The prompts we try by hand for every widget, with expected tools, widgets and must-not rules | 2026-12-28 |

## design-tools

Design editors and how agents can drive them.

| Article | Summary | Updated |
|---|---|---|
| [OpenPencil: Open-Source Design Editor That Agents Can Drive](design-tools/openpencil.md) | What it does, its CLI, MCP server and skills, releases 0.17 to 0.19, how we drew diagrams with it (including why a page cannot highlight shapes in its SVG), and what to check before adopting | 2027-01-02 |

## workflow

How we name, branch, version and commit in this workspace.

| Article | Summary | Updated |
|---|---|---|
| [Naming, Branching, Versioning and Commit Conventions](workflow/naming-versioning-and-commit-conventions.md) | The common standards side by side, what this repo adopted and why, and why it lives in AGENTS.md | 2026-12-29 |
