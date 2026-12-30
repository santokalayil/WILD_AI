# Trying the Official ag-ui-langgraph on Our Agent

> Sources: our own experiment, run with a scripted model and no project files changed, 2026-12-30
> Raw: [Spike: ag-ui-langgraph 0.2.0 over our Deep Agent graph](../../raw/agent-building/2026-12-30-ag-ui-langgraph-spike.md)
> Updated: 2026-12-30

## Overview

We asked a plain question: instead of our own translator (our events turned into AG-UI events in [ask-agent](../../projects/ask-agent/README.md)), would the official `ag-ui-langgraph` package fit our Deep Agent more natively? We ran version 0.2.0 (released 2026-12-20) against our real graph, with a scripted model so nothing was billed. The answer is: **it does not start on our graph as is, and after two small patches it works but covers less than our translator.** It is not a drop-in replacement. This is a finding about this package version and our graph, not a verdict on the idea of a native route.

## What happened, step by step

| Try | Result |
|---|---|
| Start the endpoint on our graph | Fails: `SanContext.__init__() got an unexpected keyword argument 'thread_id'`. The package copies the whole LangGraph `configurable` into the runtime context, and our context class refuses unknown keys. |
| Ignore unknown keys | Fails again: `user_name` is missing. The package never passes `context=`, so it cannot tell the agent who the user is, which catalogs the page can draw, or which widget settings apply. |
| Plain text turn (both patches in) | Works. 41 events, 24 of them `RAW` copies. Text, steps, snapshots and `RUN_FINISHED` arrive. |
| Tool turn | Works. 77 events, 46 of them `RAW`. Tool call start, end and result arrive. |
| Status lines | Not there. Steps are LangGraph node and middleware names (`model`, `tools`, `EndAfterWidgets.before_model`), not the readable labels our tools carry. Our `report_progress` lines do not appear. |
| `ask_user` question | Works with a different shape. By default the form leaves as `CUSTOM on_interrupt` carrying our form as a JSON string; `RUN_FINISHED` has no interrupt id. With `emit_interrupt_outcome=True` it carries `outcome.interrupts` with an id and our response schema. |
| Resume with the right id | Works: the tool gets `{"customer_name": "sajan"}`. |
| Resume with a wrong id | Also works. The package does not check the id. Our route rejects it. |
| Resume as cancelled | Fails the run: the package sends `__agui_cancelled__`, which our decline model does not accept, so a skip becomes a `RUN_ERROR` instead of a skipped question. |
| Model writes an `<a2ui>` block as text | The block streams as plain text (17 text events). No hold-back until complete, no validation, no retry. |
| A widget tool such as `show_chart` | The tool runs, but the chart's A2UI message is not sent as an activity event. It sits inside `metadata.langgraph.artifact` of the tool result and inside the snapshots, so the page would have to dig it out. |

## The package's own A2UI route

The package ships `a2ui_tool.py` (235 lines), a "thin adapter over `ag-ui-a2ui-toolkit`": a tool that calls its own model to write the surface. That is a second model call per surface, and it relies on a client-side A2UI middleware to paint the result. The toolkit it uses writes A2UI v0.9 (its basic catalog id is `.../v0_9/basic_catalog.json`), while our agent and page use 1.0. So it is a different design, not a drop-in for our widget tools.

## What a native route would still need from us

- A subclass or wrapper that builds our `SanContext` for each run (user, catalogs, widget settings) from the run input.
- A mapping from our tool labels and progress lines to the step events the page shows.
- Our A2UI delivery: forms and widget results as activity snapshots, plus the hold-back, validation and retry for model-written blocks.
- Our rules on resume: check the interrupt id, accept a skip, and skip open questions when the user types text.

That is most of what our translator does today. So the saving from going native would be small on the points we care about, and we would add a dependency that pins its own versions of `langgraph`, `langchain` and the A2UI toolkit.

## Where this leaves the decision

This is a recommendation; the choice is the owner's. Keep our translator for now: it already does the work the package leaves out, and the gaps above are real. Revisit if a later version passes a custom context to the graph, sends A2UI as activity events and honours a cancelled resume. The cheap parts worth borrowing now are the ideas, not the package: the `outcome.interrupts` shape (we already send interrupts in the standard way) and the habit of checking the interrupt id.

## Upstream: asking for A2UI 1.0

The AG-UI repo is MIT-licensed and open to contributions. Before filing a new issue we searched it and found that the request already exists: #3664, "a2ui-toolkit: A2UI v1.0 output (or a version option)", opened 2026-12-15. It is open with no assignee and no maintainer reply. One commenter prefers a version option over switching the default, because hosts on v0.9 would break. Another asked on 2026-12-27 to build an opt-in for the TypeScript toolkit. The Python toolkit is not mentioned there.

On 2026-12-30 we added a comment instead of a duplicate issue: it backs the version option, says the Python toolkit 0.0.6 also writes v0.9, asks whether Python follows TypeScript or needs its own issue, and offers to test. To check back on: replies, an assignee, and a branch or pull request. Other A2UI 1.0 work is already merged in the repo (demos, and an ADK path that follows the catalog version), so the direction is clear; the Python toolkit is the open question.

## What was not checked

- Checkpointer behaviour across several runs on one thread, and several interrupts open at once.
- How a page that is not CopilotKit or assistant-ui would read these events.
- Real model output. The model was scripted, so the model's own choices (which tool, how it words things) were not tested.

## See Also

- [Moving Our Agent to AG-UI: Versions and Step Log](moving-to-ag-ui.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [Streaming an Agent Turn](streaming-agent-turns.md)
