# Changelog

All notable changes to ask-agent are written here, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows
[Semantic Versioning](https://semver.org/). It stays on `0.y.z` until it is used for real.

## [Unreleased]

### Added
- Who says what. A sub-agent's words, reasoning and steps are now shown, each marked with the sub-agent run that produced them, and a run is announced when it starts and when it ends (AG-UI `SUBAGENT_STARTED` and `SUBAGENT_FINISHED`, with `subagentRunId` on everything it produces). Two sub-agents writing at once stay two whole messages. Each step also says what kind it is (`model`, `tool`, `subagent` or `update`) so a page can give it an icon.

- A sub-agent run now says which call asked it and what it was asked, so two runs of one sub-agent can be told apart. The start event carries AG-UI's own `parent_tool_call_id` (the `task` call) and the question in `metadata.task` (cut at 240 characters). The link is exact: LangGraph starts the main agent's tools step before the sub-agent speaks, and the run id is `tools:<that step's id>`.

- Tool calls are now sent to the page: for each call, the tool, its arguments (cut at 1,000 characters), what it gave back (cut at 2,000) and the sub-agent run that made it, as AG-UI's `TOOL_CALL_START`, `TOOL_CALL_ARGS`, `TOOL_CALL_END` and `TOOL_CALL_RESULT`. A call is sent whole when its tools step starts, from the step's own input, so nothing is assembled from the model's pieces. A tool that draws a widget has no result event: the widget is the result. Two switches in `widgets.toml`, both on by default: `tool_calls` (off sends nothing about calls) and `tool_results` (off keeps the calls but not the data they returned).

### Fixed
- A general rule for widgets: when a widget that fits is available (chart, table, number cards, question form), the model calls it and does not imitate it in text (ASCII art, markdown tables, lists of headline numbers, hand-written forms). The rule names only the widgets the page can draw, so a page that cannot draw one still gets the text fallback. Tables and number cards may also show made-up values when the user asks for an example, if the title says example data; real data still comes from a tool.
- When the page can draw charts, the model now uses the chart widget and never draws a chart as text. Before, the chart rule said "never invent numbers", so for a story's made-up values the model drew an ASCII graph in a code block. Real data must still come from a tool and is never invented; an illustrative chart may use made-up values if its title says they are example data. A page that cannot draw charts still gets plain text.
- The model now puts rows it worked out from a tool's data (percentages, totals) in the table widget, and is told not to write a table in markdown when the page can draw one. Before, the table tool said to use only what a tool returned, so a table of percentages the model calculated itself was typed by hand. A page that cannot draw tables still gets the markdown fallback.
- A turn no longer fails with "The response stream is closed" when pieces of two messages arrive mixed, which happens when sub-agents write at the same time. Each message now keeps its reader until the turn ends.
- A form a sub-agent wrote is no longer taken as the turn's form. (A sub-agent's words are no longer mistaken for the main agent's answer either: see "Who says what" above.)

## [0.3.0] - 2026-12-30

### Changed
- The agent is now built from a **client bundle**, a folder that says what it is for. The customer and sales demo that used to be part of the code is now the `demo` bundle, and the shared prompt no longer names customers: a client's own wording goes in its `prompt.md`.
- `widgets.toml` is now the default only. A bundle's `[widgets]` table sets the same keys for its own agent, and `ASK_WIDGETS_FILE` is just the fallback for code that runs without a bundle.
- The default user name and id are set in `ask_agent/startup.py` (they are still hard-coded until sign-in provides them). `server.py` is only the entry point.
- When a bundle has sub-agents, the prompt tells the model to write each task the way the sub-agent's description asks. Without it the model wrapped an instruction around the text, an agent that only transforms text answered the whole instruction, and the model retried: three calls where one is enough.
- Each tool call is now one line in the step list, not two. A line that shows a detail (the chart's title, a sub-agent's name) used to be sent first without it and then again with it; it is now sent once, when the detail is known, or plain if the detail has not come after 1.5 seconds. This applies to every tool, sub-agent and MCP tool.
- An MCP tool's status line says where it lives: "Calling demo MCP tool: shout…".
- The status line for handing work to a sub-agent now names it ("Asking a sub-agent: shouter…") instead of "Using task…".

### Added
- `[reasoning]` in `profile.toml` asks the model for a summary of its reasoning (`effort` and `summary`), and the AG-UI route sends it as `REASONING_*` events. It needs a model route that returns summaries (`azure/responses/<deployment>`); without the table nothing changes. The demo bundle now uses it, on the Responses route. The summary arrives as a short burst at the end of the model's step, not during the wait.
- `ASK_CLIENT_DIR` chooses the bundle to serve. Unset, the demo bundle that ships with the repo is served. A bad folder stops the start with a message that names the file and the field. Real client bundles live outside the repo.
- A `profile.toml` per bundle: name, model, the shared features to switch on (`ask_user`, `charts`, `tables`, `stats`), widget settings, MCP servers and sub-agents. A feature that is off is gone completely: its tool, its status label and its part of the prompt.
- Tools from MCP servers (`[[mcp_servers]]`): only the tools on a required allow-list, named `<server>_<tool>`, with headers read from named environment variables, a time limit, and an optional server that is skipped with a warning when it is down.
- Remote A2A agents as sub-agents (`[[subagents]]` with `kind = "a2a"`), and local sub-agents written as a prompt file in the bundle.
- Two small example servers (`examples/mcp_server.py` and `examples/a2a_agent.py`) to try both against.

## [0.2.0] - 2026-12-30

First tagged release. Version 0.1.0 was only the number in the manifest and was never released.

### Changed
- The agent talks AG-UI only. A turn is served on `POST /ag-ui`; there is no other stream route. Anything that called an older route must move to AG-UI.

### Added
- A Deep Agent server behind a small port, so the routes do not depend on the agent. A scripted demo agent (`ASK_AGENT_DEMO=1`) runs without a model.
- Replies stream as text, with a status line for each step ("Thinking…", the tool being used, a tool's own progress lines, "Putting the answer together…").
- The agent can answer with forms and widgets drawn by the page (A2UI 1.0): a question form, charts, tables and number cards. It only uses what the page says it can draw.
- Questions go out as AG-UI interrupts and are answered by interrupt id, with a check that the answer matches the open question.
- A Skip button on every question. A skipped question tells the model the user chose not to answer. Typed text while a question is open skips it and then runs the text. Turn the button off with `allow_cancel`.
- A wrong form written by the model gets one retry, with the problem named, before the user sees it.
- Settings in `widgets.toml`: which widgets are allowed, when a choice becomes buttons instead of a dropdown, a "type another answer" box, ending the turn right after a widget, showing tools' own progress lines, and hiding Deep Agents' built-in file and sub-agent tools to save tokens.
- Each turn is logged (what came in and what went out, without the text of the user's message), and LangSmith runs carry the session and user ids.
