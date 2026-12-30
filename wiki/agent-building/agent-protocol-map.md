# Where AG-UI, A2UI, A2A and MCP Sit

> Sources: AG-UI project, agentic protocols, generative UI specs and interrupts pages, 2026-12-29; A2A project, A2A and MCP, life of a task and streaming pages, 2026-12-29; Google developers blog, Introducing A2UI, 2025-12-15; this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md); our own build, 2026-12-29; assistant-ui docs, AG-UI repository and AG2 docs, search excerpts, 2026-12-30
> Raw: [Where AG-UI, A2UI, A2A and MCP sit: documentation excerpts](../../raw/agent-building/2026-12-29-protocol-map-sources.md); [A2UI agent integration guide](../../raw/agent-building/a2ui-agent-integration-guide.md); [Serve A2UI layouts from an MCP server](../../raw/agent-building/a2ui-over-mcp-guide.md); [A2UI over AG-UI without CopilotKit: search excerpts](../../raw/agent-building/2026-12-30-a2ui-over-ag-ui-without-copilotkit.md)
> Updated: 2026-12-30

## Overview

Four names are easy to line up in a row, as if a request passed through them one after another. They are not a chain. Three of them are links between parts of an agent app, and the fourth is the thing the agent writes for the user. This article records the map from the documentation, which of the four we use, and how AG-UI and A2A treat the same moment, an agent that needs input.

Status: reference. Only A2UI is used in our stack today.

## The map

| Protocol | What it links | What travels | Do we use it |
| --- | --- | --- | --- |
| AG-UI | The agent and the app the user looks at | A live stream of events: words, tool calls, state, and the questions the agent asks | No. We send our own six events. |
| A2A | One agent and other agents, such as an orchestrator and its sub-agents | Tasks handed down and results handed back | No. Our sub-agents run in the same program. |
| MCP | One agent and its own tools and data | The tool list, the calls and their results | No. Our tools are local functions. |
| A2UI | Nothing: it is a payload, not a link | A description of a screen, as plain data | Yes. The agent writes it and the page draws it. |

The AG-UI documentation puts the first three in one line each: MCP "Connects agents to tools and to context", A2A "Connects agents to other agents" and AG-UI "Connects agents to users (through user-facing applications)". It also says "These three agentic protocols are complementary" and that "a single agent can and often does use all 3 simultaneously". The A2A documentation draws the same split with two words: "MCP is vertical. It deepens a single agent" and "A2A is horizontal. It connects agents across that boundary".

## The common mix-up

A2UI is not a layer under AG-UI. Google's post says "The JSON payload can be sent to the client over A2A, AG UI, and potentially other transports", so the same screen description can ride any of the links. The AG-UI documentation says the same from its side: "AG-UI is not a generative UI specification". It lists A2UI, Open-JSON-UI and MCP-UI as specs it can carry.

OpenUI, from Thesys, belongs next to A2UI: it is also something the model writes for the page to draw, not a link. See [OpenUI Against A2UI](openui-versus-a2ui.md) for what it would replace and its maker's benchmark.

Two more facts from the A2UI post matter for a multi-agent app. "Orchestrator agents and remote A2A subagents can all generate UI layouts which are securely passed as messages, not as executable code", and "In a multi-agent system, an orchestrator agent can easily understand the lightweight A2UI message content from a subagent". So a sub-agent can write a screen, the orchestrator can pass it on, and the page draws it, with A2A on the first hop and AG-UI or something else on the second.

## How A2UI travels inside each of the others

| Carried by | How the A2UI message travels |
| --- | --- |
| A2A | As data parts with the MIME type `application/a2ui+json`. The agent advertises A2UI support on its agent card, and the two sides negotiate the A2A extension per request. |
| AG-UI | As an `ACTIVITY_SNAPSHOT` event with `activityType` set to `a2ui-surface`, and the A2UI operations under `content.a2ui_operations`. CopilotKit can produce and read these events, but it is not the only way (see below). |
| MCP | The server publishes the layout once as a resource at an `a2ui://` address with the MIME type `application/a2ui+json`. A tool call then returns only a data update, as an embedded resource, with a plain text summary for hosts that cannot draw UI. The client caches the layout by its address. |

### AG-UI without CopilotKit
The AG-UI documentation page on generative UI specs only lists A2UI as a spec it can carry; it does not say how. The convention comes from elsewhere in the AG-UI ecosystem:
- **The events.** The assistant-ui docs say the AG-UI ecosystem carries A2UI as `ACTIVITY_SNAPSHOT` events with `activityType: "a2ui-surface"` and the operations under `content.a2ui_operations`, "the convention emitted by `@ag-ui/a2ui-middleware`". That middleware is in the AG-UI repository itself, not in CopilotKit. Its code comment says one stable message id carries the whole lifecycle: a status of building, retrying or failed before the screen is drawn, then the operations once it is drawn, each replacing the last, so the drawn screen takes the place of the skeleton.
- **Not tied to CopilotKit.** assistant-ui reads these snapshots with its own `useAgUiRuntime`. AG2, a Python agent framework, has an AG-UI transport that emits one snapshot per turn, and a separate REST transport that serves the same agent without AG-UI.
- **CopilotKit** is one more producer and reader of the same events. Its renderer reads the activity snapshot, and its runtime, when `injectA2UITool: true` is set or the frontend supplies a catalog, injects the A2UI generation tool and translates tool calls and state deltas into AG-UI events.

Two limits. The example envelope in the assistant-ui docs is labelled `v0.9`, and the middleware comment mentions the v0.9 envelope spec, so whether this convention carries A2UI 1.0, the version we use, was not checked. And all of this comes from search excerpts, not full pages, and none of it was run.

Our stack uses none of the three. The agent sends A2UI over our own server-sent events stream. If we moved to AG-UI without CopilotKit, one reading of the sources (mine, not tested) is that the server would send the same operations inside one activity snapshot, and the page would pass `content.a2ui_operations` to the A2UI message processor it already has. The interactive version of this map in ask-ui lists the same three on its A2UI band, but its AG-UI line still says CopilotKit only and needs updating.

## AG-UI and A2A when an agent needs input

Both treat "needs input" as a pause that ends the stream, answered by a new request that carries ids to link it back. The words differ, because the two protocols model different things.

| Idea | A2A | AG-UI |
| --- | --- | --- |
| Unit of work | A task with a taskId. A contextId groups tasks and messages. | A run with a runId, on a thread with a threadId. |
| States | A task reports progress until it reaches an interrupted state (input-required or auth-required) or a terminal state (completed, canceled, rejected or failed). | The pages we read show no task state. A run ends with RunFinished, whose outcome is success or interrupt, or with RunError. |
| Needing input | The task goes to input-required and the server closes the stream. | The run ends with an interrupt outcome. |
| Why it paused | The status message. | A reason: tool_call, input_required, confirmation, or a custom string. |
| Answering | A later message on the same contextId, with the taskId if it continues that task. | A new run on the same thread with a resume list: an interruptId, a status of resolved or cancelled, and a payload. |
| Shape of the answer | Free parts of a message. | A payload that can be checked against the interrupt's responseSchema. |
| Progress | TaskStatusUpdateEvent, which changes the state and can carry an intermediate message, and TaskArtifactUpdateEvent for result pieces. Push notifications reach clients that disconnect. | No status object: the events themselves, such as text, tool calls, steps, state and custom events. |
| After it ends | A finished task cannot restart: "Once a task reaches a terminal state (completed, canceled, rejected, or failed), it cannot restart." A follow-up is a new task. | A resume is a new run. |

## Reading of the comparison (mine, not from the sources)

The shape is alike and the job is different. A2A describes the state of a piece of work passed between agents, so it has a state machine and status events. AG-UI describes the live stream between an agent and a page, so it has events and, for pauses, one interrupt contract. A page does not need a task state, and an orchestrator does not need to know which words are on screen.

For our own `ask_user`, a LangGraph interrupt that sends a form and resumes when a button is clicked, the nearest matches are an AG-UI interrupt with the reason input_required and an A2A task in input-required. We have neither, because the path from page to agent is our own stream. Our status line (Thinking, Reading, Drawing a chart) has no exact match in either: the closest are a TaskStatusUpdateEvent with a message in A2A, and step or custom events in AG-UI.

The ids line up loosely. A thread in AG-UI and a context in A2A both hold a conversation across requests. A2A also has a task inside the context, and AG-UI has no equivalent of it.

## What we have not checked

We read the AG-UI interrupts and events pages and the A2A task and streaming pages, not the full specifications, and we ran none of the four. The A2A task state "submitted" is not in the pages we read, so it is left out of the table. Which A2UI version a given AG-UI or A2A integration carries was not checked, except that the AG-UI example found uses v0.9.

## How we explain it in the page

The second picture of the How it works tab draws the map with OpenPencil. A button and a spotlight over each band show where a protocol sits and say what it connects, what travels over it and whether we use it. A test reads the checked-in drawing so the page and the drawing cannot drift apart. The drawing code is in [ask-diagrams](../../projects/ask-diagrams/README.md) and the page code in [ask-ui](../../projects/ask-ui/README.md).

## See Also

- [OpenUI Against A2UI](openui-versus-a2ui.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [Asking With Choices and Capabilities](asking-with-choices-and-capabilities.md)
