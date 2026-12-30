# Tool Calls in the Chat

> Sources: Local probes and a real-model browser run against the ask-agent and ask-ui code, 2026-12-30; AG-UI tool-call event fields and event-order rules from the installed `ag_ui` Python and `@ag-ui/client` JavaScript packages, 2026-12-30
> Raw: [Tool-call events, client rules and a real run](../../raw/agent-building/2026-12-30-tool-calls-in-the-chat.md)
> Updated: 2026-12-30

## Overview

Status: built and committed in ask-agent and ask-ui (2026-12-30). The agent now tells the page about each tool call it makes: which tool, with what arguments, what the tool gave back, and which agent made the call (the main agent or a sub-agent run). The page shows them as a list inside each turn's block, one folded row per call. It uses AG-UI's own tool-call events, so no event of our own was added. Both sides can switch it off, and it is on by default, results included.

## What the agent sends

A call is sent whole, as `TOOL_CALL_START`, `TOOL_CALL_ARGS` and `TOOL_CALL_END` together, when the main agent's tools step for that call starts. The step's input is the call itself, with its final arguments, so nothing has to be put together from the model's pieces. The result is sent as `TOOL_CALL_RESULT` when the tool's message arrives. Every event carries the run that made the call; the main agent's carry none.

- The arguments go as JSON text, cut at 1000 characters. A result is cut at 2000. A cut text ends in an ellipsis.
- A tool that draws a widget (a chart, a table, the question form) has no result event: the widget is the result, and its JSON would only be noise in a list. Its call is still listed.
- A call already reported is not sent twice.

## What the page shows

The turn's block draws each call where it arrived among the steps and the reasoning summaries, not in one list under all of them. Calls with no step between them share one list. A row is folded: the tool's icon, its name and, for a sub-agent's call, the run's label ("get_sales · sales-analyst #1"). Opened, it shows the arguments and the result as plain text in boxes that scroll. React writes them as text, so a tool's output cannot add markup. The block's folded line also counts them ("Worked on this · 5 steps · 4 tool calls"). A turn keeps its newest 30 calls.

In the real run with two customers, the list held the two `task` calls (the questions to the sales analyst, with its answers as results) and two `get_sales` calls labelled `sales-analyst #1` and `#2`, each with the customer's figures. A second turn after a turn with tool calls worked without an error.

## Two switches, and why there are two

- **In the agent**, `widgets.toml`: `tool_calls` (off: nothing about calls is sent) and `tool_results` (off: the calls are sent but not what they returned). Both are on by default.
- **On the page**: `showToolCalls` in `config.ts`, on by default, and `?calls=off` hides the list for one visit.

The results can be customer data, such as the sales figures. The owner decided the default is to show them. Turning results off at the agent, and not only on the page, keeps the data from leaving the server at all; the page switch only hides what already arrived.

## Rules of the AG-UI client that shaped it

The installed client checks event order and refuses a stream that breaks the rules. Three matter here:

- A call's start, arguments and end must carry the same run.
- An event that names a run needs that run to have been announced first, with `SUBAGENT_STARTED`. The agent attaches a run only once it is announced, so a call made before that is shown as the main agent's.
- A run cannot finish while a call is still open, so each call is ended at once, never left open.

A result can arrive as text or as a list of parts. The page flattens it with the library's own helper (`contentToText`), which the client package re-exports.

## Decisions and their reasons

- **Tool-call events, not a custom event.** They are AG-UI's own, so another AG-UI page can show them, and they carry the run.
- **Reported from the tools step, not from the model's pieces.** The step holds the whole call, so the arguments are final and no piece-by-piece assembly is needed. The two ways to learn of a call (the model's pieces and the step) give the same id.
- **A place among the steps, not links on the step lines.** The step lines are kept by their text, and two calls can have the same line, so a click-through per line would be ambiguous. Each call instead records how many steps were kept when it arrived (`at`) and a number in arrival order (`order`), the same as a reasoning block, and is drawn after that many steps. Before this, all calls were drawn in one list under the whole timeline, so a call was pushed to the bottom, away from its steps. Calls and blocks share one counter, so two that arrived at the same place keep their order.
- **Every row says who made it.** A sub-agent's call showed its run label but the main agent's showed none, so two rows named `get_sales` could not be told apart. A call with no run, or a run the page was never told about, now says "Agent", the name the main agent's reasoning has.
- **A call that comes again is kept once.** A paused run that resumes runs its tools step again, so the question form's call is reported again with the same id. The page keeps one row, and a result that arrives later goes onto that row, wherever in the chat it is.
- **Only the inline view has the list.** It lives inside the turn's block; the bottom box has no per-turn place for it.

## Limits

- Results can be large or private. They are cut at 2000 characters, but the first 2000 are shown to the user in full.
- A row is not joined to a run through `parent_tool_call_id`; the sub-agent's call row carries the run's label, and the question is read from the run's own metadata.
- A call is listed when its step starts, so a call the model writes but the step never runs (a run that ends early) is not listed.
- Calls made by a sub-agent started from another sub-agent were not run live.

## See Also

- [Who Says What: Telling Sub-Agent Runs Apart](who-says-what-sub-agent-runs.md)
- [Showing the Model's Reasoning in the Chat](live-reasoning-in-the-chat.md)
- [Streaming an Agent Turn](streaming-agent-turns.md)
- [Moving to AG-UI](moving-to-ag-ui.md)
