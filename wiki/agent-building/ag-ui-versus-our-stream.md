# AG-UI Compared With Our Own Stream

> Sources: AG-UI project, events page and the ag-ui-langgraph README, 2026-12-29; LangChain documentation, CopilotKit page, 2026-12-29; this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md); our own build, 2026-12-29
> Raw: [AG-UI and LangGraph: documentation excerpts](../../raw/agent-building/2026-12-29-ag-ui-langgraph-docs.md)
> Updated: 2026-12-30

> **Status: Outdated** (2026-12-30)
> This is the comparison that came before the move. We moved to AG-UI and retired our own stream; see [Moving Our Agent to AG-UI](moving-to-ag-ui.md). We did not take the ready-made `ag-ui-langgraph` package this article describes: we kept our own translator and added AG-UI output to it.

## Overview

AG-UI and our own stream do the same job: carry one turn of an agent to a page as a series of events. AG-UI is a standard vocabulary for it, and with LangGraph a package translates LangGraph's stream into that vocabulary. We wrote a small translator of our own (`stream.py` in ask-agent) that sends six events shaped to our page. Neither is clearly better for what a user sees today. AG-UI is better for plugging other agents and pages together and for features we have not needed; ours is smaller and fits our page. We have **not run AG-UI**: everything about it here is from its documentation.

Status: not decided. This article records a comparison, not a choice to switch.

## What AG-UI is

The AG-UI documentation describes an event protocol; one secondary source calls it "an open, event-based protocol". The events page groups the events like this:

- **Lifecycle:** a run starts, finishes or fails, and a run can be split into named steps.
- **Text messages:** a message starts, its words arrive in pieces, it ends.
- **Tool calls:** a call starts, its arguments stream in as they are written, it ends, and its result is sent. The page says this lets frontends "show tool executions in real-time".
- **State:** a snapshot of the agent's state, then small changes (deltas), plus a snapshot of the messages.
- **Activity, reasoning and subagent events:** in-progress activity between messages, the model's reasoning, and subagents starting and finishing.
- **Custom and Raw:** a custom event is described as "Used for application-specific custom events."; a raw event is "Used to pass through events from external systems."
- **Interrupts:** a separate page defines a standard interrupt, with a type and a reason taxonomy.

## With LangGraph

The `ag-ui-langgraph` package is described as "a complete Python integration for LangGraph agents with the AG-UI protocol, including FastAPI endpoint creation and comprehensive event streaming". Its README says it supports the AG-UI standard interrupt protocol, and that the agent reports human-in-the-loop capabilities, including approve-with-edits. LangChain's own CopilotKit page names `add_langgraph_fastapi_endpoint` from that package as part of the Python server. In our words, and as my reading of the README rather than something it says: it does the same job as our `stream.py`, but ready-made.

## Side by side

| Moment of a turn | AG-UI | Ours |
|---|---|---|
| The run ends or fails | RunFinished, RunError (and a start event) | `done`, `error` (no start event: the page just sent the message) |
| Words as they are written | TextMessageStart, Content, End | `text_delta`: an id and a piece of text |
| A tool is running | ToolCall events, sent raw to the page, which decides how to show them | a status line built on the server from the tool's own label |
| A model step starts | StepStarted, StepFinished | a "Thinking" status |
| Progress a tool reports | a Custom event | `report_progress`, shown as a status line |
| Asking the user | standard interrupts | an `ask_user` interrupt, an A2UI form, resumed by its button |
| Agent state on the page | StateSnapshot, StateDelta | none: state stays on the server |
| Reasoning, subagents | their own events | not sent |

The first five rows are the same idea in different words. The tool and ask-the-user rows are a different way of reaching the same result. The last two rows are things AG-UI offers and we do not use.

## What it would cost

Our [CopilotKit evaluation](copilotkit-generative-ui-evaluation.md) found that CopilotKit's page side wraps itself in its own provider and runtime, that its Python runtime needs a paid project, and that connecting a page straight to an AG-UI agent is called not recommended for production. That is about CopilotKit, which is the usual AG-UI client, not about the protocol itself.

## What we have not checked

- Whether an AG-UI client works without CopilotKit.
- How AG-UI carries A2UI messages to a page like ours.
- Whether the `ag-ui-langgraph` route works with a Deep Agent that has our middleware, interrupts and checkpointer.

> **Status: Outdated** (2026-12-30)
> We tried it. Version 0.2.0 does not start on our graph as is, and after two small patches it covers less than our translator. See [Trying the Official ag-ui-langgraph on Our Agent](ag-ui-langgraph-spike.md).

## Reading of the comparison (mine, not from the sources)

- Today a user sees the same thing either way, so there is no gain to switch for.
- AG-UI would start to pay if one page had to talk to agents from other frameworks, or if we wanted the page to mirror the agent's state, or standard interrupts.
- Because ask-agent sits behind a small port, an AG-UI adapter could be added at its edge later without touching the agent. This is an idea; it has not been tried.

## How we explain it in the page

The "How it works" tab of ask-ui has a section called Our way vs AG-UI, with three views drawn by OpenPencil: our path, the AG-UI path and the table above. On the table each row can be chosen, with a button over the row or with Back and Next, and a few plain words explain it. How the drawings were made, and why the buttons are laid over the picture, is in [OpenPencil](../design-tools/openpencil.md).

## See Also

- [Where AG-UI, A2UI, A2A and MCP Sit](agent-protocol-map.md)
- [Streaming an Agent Turn](streaming-agent-turns.md)
- [Evaluating CopilotKit's Generative UI](copilotkit-generative-ui-evaluation.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [OpenPencil: Open-Source Design Editor That Agents Can Drive](../design-tools/openpencil.md)
