# Streaming an Agent Turn

> Sources: LangChain documentation, LangGraph streaming page and Deep Agents repository, 2026-12-29; Model Context Protocol, tool annotations post and schema, 2026-12-29 (comparison only, not used); AG-UI project, events page, 2026-12-29 (comparison only, not used); Anthropic, thinking and progress updates documentation, 2026-12-29; A2A project, protocol specification, 2026-12-29; A2UI project, agent integration guide, 2026-12-29; our own build and measurements, 2026-12-29
> Raw: [Streaming documentation notes](../../raw/agent-building/2026-12-29-streaming-docs-langgraph-a2a-a2ui.md)
> Updated: 2026-12-30

## Overview

Status: built and committed in ask-agent and ask-ui (2026-12-29). Our chat did not stream before. The agent waited for the whole turn to finish, then sent everything at once. The pieces after it (the SSE route, the relay, the page) already pass events as they come, so the fix sits in the agent's `run_turn`. The documentation of LangGraph, Deep Agents, A2A and A2UI all point the same way: stream tokens and tool progress while the turn runs, and send each widget as soon as it is ready.

## What the documentation says

- **LangGraph:** the documented format is `stream_mode=["messages","updates","custom"]` with `version="v2"`, which needs LangGraph 1.1 or later (we run 1.3.6). `messages` carries the model's tokens, `updates` fires when a node finishes (so a tool result is ready), and `custom` carries progress that a tool sends with `get_stream_writer()`.
- **Deep Agents:** same modes. Its own tests stream with `subgraphs=True`, and tool-call arguments arrive in pieces that must be added together.
- **A2A:** streaming uses status updates and artifact chunks. A chunk has an id plus `append` and `lastChunk`. Version 1.0 wraps events as `statusUpdate` and `artifactUpdate` and drops the `final` flag. We do not speak A2A, but our events can follow the same shape (an id, an append meaning, a last-chunk marker), so a later A2A wrapper is a simple mapping.
- **A2UI:** the integration guide feeds each model chunk into the processor stream and sends messages as soon as they are ready. The stream only emits early if the model writes the root component first.

## What was built

1. **Agent.** `SanAgent.take_turn` (the port's `run_turn` calls it) reads the graph's v2 stream (`messages` and `updates`, with `subgraphs=True`) in a small reader class (`stream.py`). It sends `text_delta` events (with a message id), a `status` line when a tool call starts, and each widget when its tool finishes.
2. **Widget order.** Tools run side by side and finish in any order, so a widget waits until every call before it has finished. The page gets widgets in the order the model asked for them.
3. **Relay and page.** ask-ui passes the new events through. The page appends pieces to the bubble with the same id and shows a status line above the message box while a tool runs.
4. **Retry.** See below. Cost reporting is unchanged: the usage line still shows calls, tokens, cache share and cost.

## Results (single runs, 2026-12-29)

- **Real turn through the agent server:** a status line at 2624 ms ("Using agent_name…"), the first words at 3642 ms, done at 3916 ms. 23 word pieces in all.
- **Bursts:** 18 of the 23 pieces arrived within 3 ms of each other (3642 to 3645 ms). The other 5 came between 3656 and 3735 ms. So the Azure deployment, through LiteLLM and the Responses bridge, hands over words in bursts, not one at a time. Streaming mainly helps long answers and the status line, not short replies.
- **In a real browser** the bubble grew in steps: 9, 73, 107, then 126 characters, about 40 ms apart. A chart request showed "Reading the sales figures…" at 1677 ms and "Drawing a chart…" at 3341 ms, then the chart.
- **Cost still visible:** the server log still prints one usage line per turn (2 model calls, input 7774 tokens, 50 percent cached, cost $0.000551 for that turn).
- **Not measured:** an average over many turns, and the retry path with a real model (model-written A2UI is off by default, so retry was tested with a scripted model only).

## Catches worth remembering

- The library's fake chat model drops tool calls when it streams. The tests use a small fake that sends words, then tool calls.
- A streamed chunk's `type` is "AIMessageChunk", not "ai". Check with `isinstance(message, AIMessage)`.
- LangGraph also puts finished tool messages into the `messages` stream. Skip them.
- A short line the model writes before a tool call now shows as its own bubble. Before, only the final reply was shown.
- An older ask-ui in front of a newer agent drops the new events and shows nothing, so restart both together.

## Why three widgets in one turn appear at once

Asking for three charts in one turn showed all three at once. Timed on a real turn, the cause is the order of work, not the drawing:

- A data call came first ("Reading the sales figures…" at 2437 ms). Then the model wrote one message holding all three chart calls. The three "Drawing a chart…" lines arrived in the same millisecond, at 6305 ms.
- LangGraph starts tools only after the model has finished the whole message. The three tools then run side by side and each builds a chart in about a millisecond, so the charts arrived at 6461 ms and 6462 ms. The roughly 4 seconds of waiting before them was the model writing.
- Drawing each chart the moment its call is complete would not help with this model and bridge, because the calls themselves arrive in one burst.

Options we weighed: ask for one chart per step (looks staggered, but every step is another model call, slower and dearer, so no); leave it (the charts show a fraction of a second after the model finishes); or fade them in one after another on the page. We chose the third.

## The widget fade-in and its setting

The page fades widgets in. Widgets that arrive together are spaced out one step (250 ms) apart. This is only for the eye: all the widgets are already there. It is a page setting, on by default: `staggerWidgets` in `frontend/src/config.ts`, with `?stagger=off` to turn it off for one visit, and it is also off for reduced motion. Measured in a real browser with three charts: fully visible at 4755, 4984 and 5252 ms with it on, and all three at 4622 ms with `?stagger=off`.

Two catches. The fade-in must use `animation-fill-mode: backwards`: with `forwards` or `both` the animation would hold opacity at 1 and undo the faded look of an answered form (we checked the answered form still reads 0.45). And a widget that arrives long after the previous one must not wait for it, so the delay counts only from the last reveal.

## Does A2UI itself stream a widget part by part?

A2UI is built for it. Its documents describe the UI as a flat list of components with ID references, "easy for LLMs to generate incrementally", with renderers showing placeholders for children that have not arrived yet. For us this matters only when the model writes A2UI text, and only if it writes the root first (a form written root-first gave six separate parts while text was still arriving; written root-last it gave nothing until the closing tag). Our charts, tables, stat cards and the `ask_user` form are built in code by tools and arrive whole in one `createSurface` message, so they appear at once. A model-written form is held until it is checked (see the retry section), so that case also shows whole.

## Decision: subagent tokens stay in for now

Deep Agents has a built-in subagent. With `subgraphs=True`, its tokens would show in the chat too. We decided that is fine at this stage and we will not filter them. If it gets noisy, the main agent's tokens can be told apart by an empty namespace (`ns`) or by the `lc_agent_name` metadata.

## The retry problem and its fix (built)

Our retry loop checks the finished reply and, if the form is wrong, asks the model again. With streaming, words are already on screen, so a retry cannot take them back. The fix has two parts:

- **Forms and charts built by tools:** the check is inside the tool. A bad form comes back to the model as a tool error, the model fixes it in the same turn, and the user never sees the failed try. This was already true; a test now covers a form tool call that cannot work.
- **A2UI the model writes as text** (off by default): only the A2UI block is held until it is complete and valid, while plain text streams freely. A bad block is retried alone. The retry message says the user already read the words and asks for only the corrected form, and the retry's words are never shown. Because the block is held, nothing half-drawn ever reaches the page, so A2UI's repair path (`update=true`, or `deleteSurface`) is not needed here.

## Progress status: "Thinking…" between steps

A turn has gaps where the model is writing and nothing else changes on the page. Before this change the status line from the last tool stayed on screen through the gap, so it read as stale ("Reading the sales figures…" for about 3.7 s while the model wrote its next message).

- **Agent.** The graph stream also asks for the `tasks` mode. A task start carries an `input` key and a finish carries a `result` key. When a task named "model" starts, the agent sends a "Thinking…" status. It is honest: the model really has started a step.
- **Page.** It shows "Thinking…" the moment a message is sent, before the agent says anything, and clears the line when the turn ends. A small dot beside the line pulses, and the pulse stops when the OS asks for reduced motion.
- **Measured** (real model, headless Chrome, three diagrams in one request, details in the raw note): Thinking… at 34 ms, Reading the sales figures… at 2716 ms, Thinking… at 2959 ms, Drawing a chart… at 6489 ms, no status at 6774 ms with 3 widgets on the page. The old agent showed the stale line for about 3.7 s instead.
- **Catch.** The agent server must be restarted together with the page, since only the new agent sends the second "Thinking…".

> **Status: Outdated** (2026-12-30)
> The page no longer shows one status line, and the second step no longer says "Thinking…". The page keeps finished steps in a list and the step after a tool has its own line; see "The step list near the message box" below. The agent-side `tasks` idea above still stands.

## The step list near the message box
**Why.** With one line replaced by the next, "Thinking…" was on screen for most of the wait and the real steps flashed by. One real turn timed event by event: Thinking… for about 2.0 s, the tool line for about 0.5 s, "Found 6 months of sales for Sajan" for 4 ms, then Thinking… again for about 3.1 s, 5962 ms in all. The lookup tool is fast and the two model steps are the wait, so the lines were true. The first two tool lines also arrive in the same millisecond, because the Azure model through LiteLLM sends a tool's name and its arguments in one burst.

**What was built.**
- **Page.** Finished tool steps stay on screen with a tick and only the current one pulses. The model-step lines, "Thinking…" and "Putting the answer together…", only flash: they show while they last and are dropped, because a tick for "Thinking" at the top of every list says nothing the user needs. At most 4 finished steps are kept. "label…" followed by "label: detail…" counts as one step (the colon is required, so two tools whose names start alike stay apart), and the same line said twice is ignored, since the page and the agent both say "Thinking…" at the start. The list clears when answer text or a widget arrives, or the turn ends. The rules are in `steps.ts`, with no React in them.
- **Agent.** The model step that follows a tools step says "Putting the answer together…" instead of "Thinking…" again. It does not say "Writing the answer…", because that step can call another tool, and in the real run below a chart call followed it.

**Measured** (real model, headless Chrome, a bar chart request, the list sampled about every 40 ms; details in the raw note): Thinking… at 69 ms; Reading the sales figures… at 3019 ms; Reading the sales figures: Sajan… at 3103 ms, replacing the line before it; the three steps and Putting the answer together… at 3356 ms; Drawing a chart… at 5230 ms; no list at 6099 ms with 1 widget on the page.

> **Status: Outdated** (2026-12-30)
> The list measured above was the first version, which also kept "Thinking" and "Putting the answer together" as ticked lines. After the user said "Thinking" only needs to flash, those two lines are no longer kept. The same request then gave: Thinking… alone at 189 ms; Reading the sales figures: Sajan… at 3272 ms; the two tool ticks with Putting the answer together… current at 3485 ms; Drawing a chart: Sajan's Monthly Sales… current at 4899 ms; no list at 5718 ms. Details are in the raw note.

**Catches.**
- The agent must be restarted with the page. The first browser run, against the old agent, showed "Thinking" twice in the list (the first version kept it as a tick).
- Run the agent's tests from its project folder. One test reads `../ask-ui/frontend/src/catalog.ts` and fails with a file-not-found error from the repo root.

**Not checked.** A long turn with more than four finished steps in a browser (the cap is tested alone), a screen reader on the live region, and the reduced-motion setting on the new list.

## Progress lines that are not hard-coded

**What.** The status line above the message box now comes from three places, none of them a per-tool table in the stream code:

1. **The tool's own label.** A tool carries it: `@labeled("Drawing a chart", detail="title")` above `@tool`. A tool with no label shows "Using <name>…".
2. **A detail from the arguments.** The label names an argument; once its text is complete the line becomes "Drawing a chart: Monthly Share of Sales — Sajan…" (a title from a real run).
3. **The tool's own report.** A tool calls `report_progress("Found 6 months of sales for Sajan")` while it runs. This one has a switch, `tool_progress` in `widgets.toml`, on by default.

**Why.** The first version had one hard-coded string per tool name in `stream.py`. That is fine for ten tools of one demo agent and wrong for an agent that will be given other tools and other goals: every new tool would need a change in code that has nothing to do with it. The documentation points the same way. The one we use is LangGraph: `get_stream_writer` is its documented way for a tool to send "custom progress events". Two protocols we do **not** use show the same idea, so it is a common pattern and not our invention: MCP gives each tool a human-readable `title` that travels with the tool definition (that is where the label idea comes from), and AG-UI streams tool arguments as they are written so that frontends can show tool executions in real time (that is where the detail-from-arguments idea comes from). They are comparisons only; nothing here depends on MCP or AG-UI. (Anthropic's `display: "updates"` returns the model's own progress notes between tool calls; it is documented for Claude models, and we run an Azure GPT model through LiteLLM, so it does not apply to us.)

**How.**
- *Label.* `@tool` has no `metadata` option (only `extras`, which can be sent on to the model provider), so a small decorator sets the label in the tool's `metadata` after the tool is built. `labels_of(TOOLS)` reads them all once, from the same `TOOLS` list the graph is built from, so the two cannot disagree.
- *Detail.* The arguments arrive in pieces, collected per message and call index so that parallel calls do not mix. A partial-JSON parser is not enough: it returns a half-written string as if it were the value, and drops a half-written key. So the detail is taken only when the closing quote of the string has arrived, and shown once.
- *Report.* The graph is streamed with the `custom` mode added; `report_progress` writes `{"progress": text}` and the reader turns it into a status line. Outside a graph run it does nothing (LangGraph raises `RuntimeError`, or `KeyError` when a tool is called directly; both are caught).
- *Switch.* With `tool_progress = false` the agent does not ask for the `custom` stream at all, which makes the writer a no-op, and the reader also drops such parts as a second guard. The lines naming the tool and "Thinking…" never depend on it.

**Measured, and what did not work as hoped.** With the real model, one request for three charts gave: Thinking… at 186 ms; "Reading the sales figures: Sajan…" at 2518 ms; the tool's own "Found 6 months of sales for Sajan" at 2902 ms; Thinking… at 2905 ms; then, at 5848 to 5850 ms, the three "Drawing a chart" lines, each with its own chart title after a colon, the widgets at about 6001 ms and done at 6008 ms. The names and the arguments of the three chart calls arrived together at the end of the model's step. So the detail line adds information, but it does **not** fill the roughly 2.9 s wait: through this Azure and LiteLLM path the model's arguments are not streamed piece by piece to us, the same bursting seen for the words. A provider that streams arguments would show the title while it is being written. The wait itself is the model typing the chart data into its arguments, and the larger saving would be a chart tool that points at data an earlier tool already returned, so the model need not retype it (an idea, not tried).

**Catches.**
- The report costs nothing to add to a fast tool but is not seen there: our demo tools answer in about a millisecond, so "Found 6 months of sales" flashes by. It earns its place with slow tools (a database, an API).
- The first matching key wins when reading a detail, so a same-named key nested in a value could be mistaken for it. The labelled argument is a top-level text such as `title`, written early.
- Three parallel calls give three lines in the same instant; the page shows the last. That is fine for status lines but means the line does not list all three.

## See Also

- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Asking the User With Forms](asking-the-user-with-forms.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [LangSmith IDs and Metadata](langsmith-ids-and-metadata.md)
- [Showing the Model's Reasoning in the Chat](live-reasoning-in-the-chat.md): the reasoning summary that streams as its own events, and when it arrives
- [Who Says What: Telling Sub-Agent Runs Apart](who-says-what-sub-agent-runs.md): how sub-agent words, reasoning and steps are told apart from the main agent's
