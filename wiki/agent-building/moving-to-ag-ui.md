# Moving Our Agent to AG-UI: Versions and Step Log

> Sources: npm and PyPI package pages; @ag-ui/a2ui-middleware README and code; ag-ui-protocol 1.0.1 Python package; this repo's [ask-agent](../../projects/ask-agent/README.md) project; our own runs, 2026-12-30
> Raw: [Moving our agent to AG-UI: versions checked and step 1 result](../../raw/agent-building/2026-12-30-ag-ui-move-versions-and-step-1.md)
> Updated: 2026-12-30

## Overview
We are moving the link between the agent and the page from our own six-event stream to AG-UI, one step at a time, with the old stream kept until the page has switched. The A2UI screens will ride inside an AG-UI `ACTIVITY_SNAPSHOT`, as described in [Where AG-UI, A2UI, A2A and MCP Sit](agent-protocol-map.md). This article records the versions we checked, what the libraries can and cannot do, and what each step found. Each step is one code commit and one commit for what it taught.

## Versions
A2UI needed no upgrade: the A2UI SDK is 0.15.0 with core 0.10.0 on PyPI, and the page packages are `web_core` 0.19.1 and `react` 0.17.3 on npm, which is what our projects already use. For AG-UI the released packages are `ag-ui-protocol` 1.0.1 for Python and `@ag-ui/client`, `@ag-ui/core` and `@ag-ui/encoder` 1.0.9 for JavaScript.

## What the released Python package covers
`ag-ui-protocol` 1.0.1 already has everything the plan needs, checked by importing it: activity snapshot and delta events, interrupts (`outcome` on a finished run, a `resume` field on the run input, and the `Interrupt`, `ResumeEntry` and `RunFinishedInterruptOutcome` types), sub-agent events and reasoning events. A snapshot built with a 1.0 A2UI operation encodes without trouble. The run input takes camelCase keys. The library accepts an empty text delta, so our code skips empty text itself.

## The A2UI middleware: young, JavaScript, and v0.9 by default
`@ag-ui/a2ui-middleware` is at 0.0.16, so it is young, and it is JavaScript. Our agent is Python, so we do not use it; we send the snapshots ourselves. Two facts from its README matter for the version question:
- It speaks A2UI 1.0 only when the host declares it: the catalog the host registers decides the protocol, and without a declaration it keeps emitting `version: "v0.9"`.
- The two versions are not interchangeable. A 1.0 catalog expects `{"@path": ...}` bindings and `{"@call": ...}` functions, and a v0.9 catalog expects `{"path": ...}` bindings. A payload that contradicts the declaration is never painted.

So the snapshot convention is the wrapper, and our own 1.0 operations go inside it. We write them in 1.0 ourselves.

## Steps
| Step | What | Status |
| --- | --- | --- |
| 1 | `POST /ag-ui` on ask-agent: a text turn as run started, text messages in pieces, run finished or run error | Done |
| 2 | A2UI screens as `ACTIVITY_SNAPSHOT` with version 1.0, and status lines as steps | Done |
| 3 | Pass `renderer_capabilities` on the AG-UI route, then `ask_user` forms as an AG-UI interrupt and the answer as `resume` | Next |
| 4 | The page reads the stream with `@ag-ui/client` and passes the operations to the A2UI processor it already has | Not started |
| 5 | The ask-ui relay passes the stream through, our own stream is retired, wiki and explainer updated | Not started |

## Step 1: what was built and found
`ask_agent/ag_ui.py` turns our turn events into AG-UI events, and `POST /ag-ui` serves them. The thread id is the session id and the text is the newest user message. Pieces of one message that share an id become one AG-UI message, and a failed turn closes any open message and ends with a run error carrying a fixed sentence, never the exception text. Screens and status lines are dropped for now, and `POST /turn` is unchanged. Run against the real model, the reply arrived as a started run, one assistant message written in pieces, and a finished run; a body that is not an AG-UI run input got a 422. The ask-agent tests passed, 284 of them, 9 new.

## Step 2: what was built and found
An A2UI screen now leaves as an `ACTIVITY_SNAPSHOT` with `activityType` `a2ui-surface`, `replace` true and the operations under `content.a2ui_operations`. A status line becomes a step: it starts when the line arrives and finishes when the next line arrives or the run ends. The ask-agent tests passed, 291 of them. Run against the real model with a chart request, the stream was a started run, eight status lines as steps, one snapshot and a finished run.
- **One operation paints a whole screen.** In A2UI 1.0 the `createSurface` message carries its components inline, so the chart snapshot held a single operation. The snapshot still holds a list, because a surface can get more operations later, and each snapshot is a full replay of the surface.
- **The message id includes the run id.** The convention in the AG-UI middleware keys the id on the outer tool call. Ours is `a2ui-surface-<runId>-<surfaceId>`, so a surface id that the model reuses in a later run does not overwrite the earlier screen. This is our choice.
- **Status lines are steps, not tool calls.** AG-UI has a step event pair with a free-text name, which fits a line like Drawing a chart. The alternatives were a custom event or real tool-call events; a step needs no extra convention. This is our choice, and how a page shows steps is decided in step 4.
- **Not carried yet:** `renderer_capabilities`. On the AG-UI route the agent treats a run as if the page sent nothing, which allows every catalog. It moves to step 3.

## What is not checked
- The page side: nothing reads `/ag-ui` yet.
- Whether `@ag-ui/client` 1.0.9 can read activity snapshots without CopilotKit, and how the interrupt and resume round trip behaves with our LangGraph forms. Steps 3 and 4 will show.
- The middleware's code was only searched for version strings and its README read; none of it was run.

## See Also
- [Where AG-UI, A2UI, A2A and MCP Sit](agent-protocol-map.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
