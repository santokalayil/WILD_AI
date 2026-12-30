# ask-agent

The agent server behind ask-ui. It runs the agent and streams its replies (text and A2UI forms) as AG-UI events from `POST /ag-ui`. ask-ui relays the page's requests to it over HTTP, so the agent and the page can run, deploy and change separately.

Status: the Deep Agent (the same one as in the scratch notebook) answers through `SanAgent`. Turns stream: the words as the model writes them, a status line while a tool runs, and each widget as soon as its tool is done (`stream.py`). Sign-in is not done yet.

## Layout

- `ask_agent/llm.py`, `context.py`, `atoui.py`: the agent's parts, same names as the notebook. The customer and sales tools are the demo client's own, so they live in its bundle (`ask_agent/bundle/demo/tools.py`), not here.
- `ask_agent/san_agent.py`: the Deep Agent assembled as in the notebook (`build_agent`), plus `SanAgent`, the class that plugs it into the `Agent` port (`port.py`).
- `ask_agent/port.py`: the `Agent` port. A new adapter inherits it and writes `take_turn` (its own turn), and `open_questions` if it ever asks the user something. Callers use `run_turn`, which is in the port and checks, once for every adapter, that a resume answers exactly the open questions before the adapter runs anything.
- `ask_agent/demo.py`: `DemoAgent`, a scripted second adapter with no model (see Run it).
- `ask_agent/ask_chart.py`: the `show_chart` tool. The model gives a chart type, a title and the rows it got from a tool (`get_sales` has made-up monthly sales); code checks that the chart can be drawn and writes the A2UI message. The message travels as the tool result's artifact, so the model never copies the numbers again. The shared `createSurface` shape lives in `ask_agent/catalog.py`.
- `ask_agent/ask_widgets.py`: `show_table` (columns and rows) and `show_stats` (up to six number cards in a row), built the same way as `show_chart`. `list_customers` and `get_sales_summary` are made-up data for them to show. Component ids must be plain identifiers (`stat_1`, not `stat-1`); the page rejects hyphens.
- `ask_agent/ask_form.py`, `ask_user.py` and `widgets.py`: the `ask_user` form. The model only says which fields it needs, and the valid `options` when it knows them (the prompt tells it to look them up with a tool first). Code picks the widget for each field: no options is a text box; options are **buttons** (one field, at most 3 options, each label at most 24 characters), else a **dropdown** (the page's own `Select`), else **chips** (the basic `ChoicePicker`), else a text box, depending on what the page can draw and what `widgets.toml` allows. The model may add an optional `style` (buttons, chips or dropdown) to a field. It is ignored unless `allow_style_hint = true` in `widgets.toml` (the model used it too often and chose a dropdown for two short options); when honoured it is only a suggestion, used if the page can draw it, the config allows it and it fits (buttons need a one-field form, few options and short labels). A one-field choice also gets an "other" box to type another answer, so a wrong option list never traps the user. A choice answer is checked against its options before the model sees it, unless the form has an "other" box. Every form also has a **Skip** button (`allow_cancel` in `widgets.toml`, on by default) that sends the `user_cancel` event with nothing, so the user can walk away from the question without typing anything. The page turns the click into a `cancelled` resume entry, and the agent tells the model that the user chose not to answer; the run carries on. (If a client sends the click as a message instead, it skips every open question.) Every form names the basic catalog; only the `Select` is tagged as ours.
- `ask_agent/progress.py`: the status lines are not hard-coded per tool. A tool carries its own label (`@labeled("Drawing a chart", detail="title")` above `@tool`; a tool without one shows "Using <name>…"). The `detail` names an argument whose text is added after a colon ("Drawing a chart: Sajan sales…") once its closing quote has been written, never half a word. A call gets exactly one line: a tool with a detail is announced when the detail is known (or plain, if it has not come after 1.5 seconds or when the model's step ends, whichever is first; `DETAIL_PATIENCE` in `stream.py`), so the page never shows "Drawing a chart…" and then "Drawing a chart: Sajan sales…" for the same call. This holds for every tool, sub-agent and MCP tool alike. A tool can also report what it is doing while it runs with `report_progress("Found 6 months of sales")`; that part is on by default and `tool_progress = false` in `widgets.toml` turns it off (the agent then does not even ask LangGraph for the `custom` stream). With the Azure model through LiteLLM the tool call and its arguments arrive together at the end of the model's step, so the line shows at the end, not while the model writes.
- `ask_agent/widgets.toml`: which widgets may be used (`allow`, `"all"` or a list of `text, dropdown, buttons, chips, chart, table, stats`), the thresholds for buttons, and `allow_other`. A widget is used only if the page can draw it and the file allows it. A client bundle can set the same keys in a `[widgets]` table of its `profile.toml`; that wins for the agent built from the bundle. `ASK_WIDGETS_FILE` (another file) is now only the fallback for code that runs without a bundle's config, such as tests.
- **Cost.** Every model call re-reads the whole start of the request, which the provider caches (a cache read costs a tenth of normal input). So the start is kept small and identical from call to call:
  - `hide_builtin_tools` (off by default) hides Deep Agents' file and subagent tools (`UNUSED_BUILTINS` in `page_support.py`), about a quarter of the start. It is off because the model then stopped asking which customer was meant and showed a table instead (forms in about 2 of 22 runs, against 18 of 24 with the tools visible). Turn it on only after checking that the agent still asks.
  - `a2ui_prompt` in `widgets.toml` is `"off"` by default: the A2UI writing guide (about 4,500 tokens) is only sent when the model may write its own free-form UI. `"lean"` sends it for only the listed `a2ui_components` and `a2ui_functions` (about 17% smaller; the rest of the guide cannot be pruned), `"full"` sends all of it. Forms, charts, tables and number cards are drawn by code and never need it.
  - `end_turn_after_widgets` (on by default) ends the turn as soon as a chart, table or number cards are drawn, instead of paying for one more call that only writes a closing line. The prompt tells the model to write its sentence in the same message as the widget call and to call every widget it needs in one step. A failed widget never ends the turn.
  - `tests/test_prompt_start.py` fails if anything that changes (user, session, time) gets into the system prompt or the tool list. Do not shrink the start below 1,024 tokens: the provider does not cache shorter requests.
  - Each turn logs one `turn usage` line with the calls, input, cached share, cache writes, output and cost. A low cached share on a warm session means the start changed.
- `ask_agent/catalog.py` and `ask_catalog.json`: the page's own catalog, which holds only Chart, Table, Stat and Select, kept here as a file and loaded with `Catalog.from_json` (the A2UI guide "How to Define a Catalog" does it this way). A surface names the basic catalog as its default and each of our components carries `@catalogId` (`custom()`), so the basic components are not repeated. Tests check every widget message against this file. The file is written from the page's own export: after changing ask-ui `src/catalog.ts`, run `./commands.sh catalog` in ask-ui. A test there fails if the file is out of date.
- `ask_agent/reply.py`: turns the model's text into chat text and A2UI messages.
- `ask_agent/app.py`: the FastAPI app with `POST /ag-ui` (the agent as AG-UI events). `server.py` builds it with the agent that `startup.py` (`create_agent`) picks: the real agent built from one client bundle, or the scripted demo agent when `ASK_AGENT_DEMO=1`.
- `ask_agent/ag_ui.py`: turns our turn events into AG-UI events (`ag-ui-protocol` 1.0.1). Steps 1 to 3 of the move to AG-UI: text, A2UI screens (as `ACTIVITY_SNAPSHOT` events), status lines (as steps), and the questions the agent asks the user (as an interrupt, answered by a resume).

## Run it

```
uv run uvicorn ask_agent.server:app --port 9000
uv run pytest
```

Model settings (Azure through LiteLLM) are environment variables, see the example env file at the repo root. LiteLLM looks for an env file in the working folder and its parents when it is imported, so a real env file at the repo root is picked up without any flag. That also means any run from this repo can make real, billed model calls. The tests use a scripted model and make none.

`ASK_USER_NAME` sets the name the `user_name` tool returns (default is hard-coded in `startup.py` until sign-in provides it). `ASK_USER_ID` sets the `user_id` recorded in LangSmith trace metadata (default `demo-user`, also hard-coded until sign-in provides it).

`ASK_AGENT_DEMO=1 uv run --no-env-file uvicorn ask_agent.server:app --port 9000` serves a scripted demo agent (`ask_agent/demo.py`) instead: it asks for a customer with a form and thanks you for the name, and it needs no model and no env file. It is a second adapter of the `Agent` port, so the same routes serve it. Use it to try the page offline.

## Client bundles

One server runs one **client bundle**: a folder that says what this agent is for. The agent's code does not change from client to client; the folder does.

```
my-client/
  profile.toml       what is switched on
  prompt.md          the client's own wording (optional)
  tools.py           the client's own tools, a list called TOOLS (optional)
  subagents/*.md     the prompts of local sub-agents (optional)
```

`ASK_CLIENT_DIR=/path/to/my-client uv run uvicorn ask_agent.server:app --port 9000` serves that folder. Unset, the **demo bundle** (`ask_agent/bundle/demo/`) is served: every shared feature on, a customer-and-sales tool set, and one local sub-agent. It is the showcase and the test bed. Only the demo ships in this public repo; real client bundles live outside it, so no client name or data lands here. A bad folder stops the start with a message that names the file and the field.

`profile.toml` keys:
- `name`: the persona's name. `model`: the LiteLLM model name (the client's own model settings stay in the environment).
- `features`: shared features to switch on, by name: `ask_user`, `charts`, `tables`, `stats` (`ask_agent/features.py`). A feature that is off is gone completely: its tool, its status label and its part of the prompt.
- `[widgets]`: the keys of `widgets.toml`, only the ones that differ.
- `[reasoning]`: ask the model for a summary of its reasoning, which the page shows live. `effort` (`low`, `medium`, `high`; default `medium`) and `summary` (`auto`, `concise`, `detailed`, `off`; default `detailed`; `off` sets the effort and asks for no text). Leave the table out and nothing is asked and nothing changes. It only works on a model route that returns summaries: for Azure through LiteLLM that is `azure/responses/<deployment>`, not `azure/<deployment>` (Chat Completions returns reasoning tokens but no text). The summary is written by the provider and is not the model's raw chain of thought. It arrives as a short burst at the end of the model's step, just before the answer, not during the wait. Sub-agents that name their own `model` are built without it.
- `[[subagents]]` with `kind = "local"`, `name`, `description`, `prompt` (a file under the bundle folder) and `tools` (names of the bundle's tools).
- `[[subagents]]` with `kind = "a2a"`: a remote [A2A](https://a2a-protocol.org) agent used as a sub-agent. `name`, `description` (what the main agent reads to decide when to hand work over, and what the task must contain: for an agent that takes exact input, say so, for example "the task must be exactly the words to shout and nothing else"), `url` (the agent's base address; its card is read at start), `headers_env`, `optional` and `timeout_seconds` as for MCP servers. The main agent hands over one task through Deep Agents' `task` tool and gets one answer back; the status line reads "Asking a sub-agent: <name>…". A timeout, a failed task, an empty reply or a server that went away comes back as a short sentence for the model, not an exception. An agent that asks for more input is returned as its question; carrying on that conversation is not built. `kind = "agent-protocol"` is reserved and stops the start with "not built yet". Try it with `uv run python examples/a2a_agent.py --port 8102`: the demo profile points there.
- `[[mcp_servers]]`: tools from an MCP server over Streamable HTTP. `name`, `url`, and `tools`, a required allow-list (there is no "all tools"): each one is used as `<name>_<tool>` and shows the status line "Calling <name> MCP tool: <tool>…". `headers_env` maps a header to the *name* of the environment variable that holds its value (the value never goes in the file or the logs; a missing variable stops the start and is named). `optional = true` skips a server that is down, or lacks an allowed tool, with a warning; otherwise the start stops. `timeout_seconds` (default 30) limits the start-up check and each call; a call over the limit gives the model an error text, not an exception. Each call opens its own short connection. Try it with `uv run python examples/mcp_server.py --port 8101`: the demo profile points there. It uses the `mcp` client directly, because `langchain-mcp-adapters` does not import against `mcp` 2.x.

A whole `profile.toml` (the addresses and variable names are made up; no real value ever goes in the file):

```toml
name = "Acme Assistant"
model = "azure/responses/gpt-6-luna"
features = ["ask_user", "charts"]

[reasoning]
effort = "low"
summary = "concise"

[widgets]
allow = ["text", "buttons", "chart"]

[[mcp_servers]]
name = "orders"
url = "https://orders.example.com/mcp"
tools = ["lookup_order"]
headers_env = { Authorization = "ORDERS_MCP_AUTH" }
timeout_seconds = 20

[[subagents]]
kind = "a2a"
name = "refunds"
description = "Decides and records refunds. Give it the order number and the reason."
url = "https://refunds.example.com"
headers_env = { Authorization = "REFUNDS_AUTH" }
optional = true
```

To see all of it work without any client: start the two example servers (`uv run python examples/mcp_server.py --port 8101` and `uv run python examples/a2a_agent.py --port 8102`), then start the agent without `ASK_CLIENT_DIR`. The demo bundle uses `demo_shout` from the first and hands tasks to `shouter` on the second. With them off, the demo logs a warning for each and starts without them.

The prompt is put together in this order: the persona, the shared rules, the client's `prompt.md`, then the piece for each feature that is on. Nothing in the shared rules names a domain, so a client's examples go in its `prompt.md`. Secrets never go in a bundle: when a header is needed, the profile names the environment variable that holds it.

## What a run does

The AG-UI thread id is the session id: it keeps one memory per session (in memory, so it is lost on restart). What the page can draw (the `context` entry below) is sent with every run, because the spec scopes capabilities to one message. The agent reads the catalog ids, writes them to the trace metadata (`a2ui_catalogs`, as `basic` and `ask`) and to the log (`catalogs=basic,ask`), and adapts every run (`capabilities.py`, `page_support.py`). Both catalogs, or nothing sent: everything, as before. Only `basic`: the chart, table and stats tools are hidden and the prompt says so; a choice is drawn as buttons or chips instead of a dropdown. Neither (an unknown catalog, or an empty list): the form tool is hidden too and the model answers in plain text. Our widgets sit inside basic Card, Row and Column, so `ask` alone counts as neither. A run without it is treated as "not sent", not as "no A2UI". A model that writes A2UI as text (off by default) has that part held back from the words, checked, and sent after them only if it is fine.

## POST /ag-ui
The body is an AG-UI `RunAgentInput` (`threadId`, `runId`, `state`, `messages`, `tools`, `context`, `forwardedProps`). The `threadId` is the session id, and the text is the newest user message; a body with no user message and no resume, or one that is not a run input, gets a 422. The reply is a stream of AG-UI events:
- `RUN_STARTED`, then `RUN_FINISHED`, or `RUN_ERROR` with a fixed sentence (never the exception text) after closing anything still open.
- Each chat message as `TEXT_MESSAGE_START`, one `TEXT_MESSAGE_CONTENT` per piece, and `TEXT_MESSAGE_END`.
- Each A2UI screen as an `ACTIVITY_SNAPSHOT` with `activityType: "a2ui-surface"`, `replace: true` and the operations under `content.a2ui_operations`. These are our own A2UI 1.0 messages. The message id is `a2ui-surface-<runId>-<surfaceId>`, and the operations of one surface build up in one snapshot, so each snapshot can be replayed alone. A message with no surface id is dropped and logged.
- Who says what: a sub-agent run is announced with `SUBAGENT_STARTED` (run id, name, parent run, the `parent_tool_call_id` of the call that asked it, and what it was asked in `metadata.task`), everything it says, thinks or does carries `subagentRunId`, and `SUBAGENT_FINISHED` ends it. The main agent's events carry none. Its words arrive as their own messages (with `name` on the start), so two sub-agents at once stay two whole messages. A step carries `metadata.kind`: `model`, `tool`, `subagent` or `update`.
- Tool calls: each call is sent as `TOOL_CALL_START`, `TOOL_CALL_ARGS` and `TOOL_CALL_END` together (tool name, arguments as JSON text cut at 1,000 characters), then `TOOL_CALL_RESULT` when the tool is done (what it returned, cut at 2,000 characters), each carrying the run that made it. They come from the tools step's own input and the tool's message, not from the model's pieces. A tool that draws a widget has no result. `tool_calls = false` in `widgets.toml` sends none of this; `tool_results = false` keeps the calls and drops what they returned (it can hold customer data). Both are on by default. When a paused run resumes, the question form's call is reported again with the same id.
- The model's reasoning summary, when the bundle asked for one, as `REASONING_START`, `REASONING_MESSAGE_START` (role `reasoning`), one `REASONING_MESSAGE_CONTENT` per piece, then `REASONING_MESSAGE_END` and `REASONING_END`. A block is closed as soon as anything else happens (another event, another reasoning id, the end of the run, an error). It is not a chat message.
- Each status line as a step: `STEP_STARTED` with the line as `stepName`, and `STEP_FINISHED` when the next line arrives or the run ends.

What the page can draw goes in the run input's `context` list, as one entry whose `description` is `A2UI renderer capabilities` and whose `value` is the A2UI capabilities as JSON text (`{"1.0": {"supportedCatalogIds": [...]}}`). AG-UI has no field for this, so the entry is our own choice. An entry that is not JSON or not capabilities gets a 422, other entries are ignored, and no entry means "not sent" (everything is allowed).

A question for the user (the `ask_user` tool) is the form as a snapshot, then `RUN_FINISHED` with `outcome: {"type": "interrupt", "interrupts": [{"id", "reason": "input_required", "responseSchema"}]}`. `responseSchema` is the JSON Schema of the answer, and the run is paused until it comes. If the model asks two questions at once, there are two snapshots and two interrupts. Each interrupt has `metadata: {"surfaceId": ...}`, the surface of its form, so a page with several open forms can tell which answer belongs to which question. The answers are the next run's `resume`: one entry per open question, with `status: "resolved"` and the answer as `payload`, for example `{"interruptId": "...", "status": "resolved", "payload": {"customer_name": "Sajan"}}`. A resume wins over the user messages in the history, because a client sends the whole history again. The agent checks the ids against the questions that are really open: the list must cover every open question and nothing else (the AG-UI spec says omission is not abandonment), or the run ends with `RUN_ERROR` (`code: "invalid_resume"`, a sentence written for the client) and the questions stay open. The same entry sent twice is one answer; two different answers for one id get a 422. A blank answer is refused in words and the question stays open. A question the user walked away from is a `cancelled` entry with no payload (any payload sent is ignored): the model is told that the user chose not to answer, and the run carries on. Answers and cancels can be mixed in one resume, and the same id both answered and cancelled gets a 422. The `responseSchema` the client sees is the plain answer; the decline is a status, so it is not in that schema. LangGraph checks the resume against "the answer or a decline", so anything else is refused like a blank answer.
