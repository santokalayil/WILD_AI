# ask-agent

The agent server behind ask-ui. It runs the agent and streams its replies (text and A2UI forms) over server-sent events from `POST /turn`. ask-ui talks to it over HTTP, so the agent and the page can run, deploy and change separately.

Status: the Deep Agent (the same one as in the scratch notebook) answers through `SanAgent`. Streaming tokens, a retry on bad A2UI text and sign-in are not done yet.

## Layout

- `ask_agent/llm.py`, `context.py`, `tools.py`, `atoui.py`: the agent's parts, same names as the notebook.
- `ask_agent/san_agent.py`: the Deep Agent assembled as in the notebook (`build_agent`), plus `SanAgent`, the class that plugs it into the `Agent` port (`port.py`).
- `ask_agent/ask_chart.py`: the `show_chart` tool. The model gives a chart type, a title and the rows it got from a tool (`get_sales` has made-up monthly sales); code checks that the chart can be drawn and writes the A2UI message. The message travels as the tool result's artifact, so the model never copies the numbers again. The shared `createSurface` shape lives in `ask_agent/catalog.py`.
- `ask_agent/ask_widgets.py`: `show_table` (columns and rows) and `show_stats` (up to six number cards in a row), built the same way as `show_chart`. `list_customers` and `get_sales_summary` are made-up data for them to show. Component ids must be plain identifiers (`stat_1`, not `stat-1`); the page rejects hyphens.
- `ask_agent/ask_form.py`, `ask_user.py` and `widgets.py`: the `ask_user` form. The model only says which fields it needs, and the valid `options` when it knows them (the prompt tells it to look them up with a tool first). Code picks the widget for each field: no options is a text box; options are **buttons** (one field, at most 3 options, each label at most 24 characters), else a **dropdown** (the page's own `Select`), else **chips** (the basic `ChoicePicker`), else a text box, depending on what the page can draw and what `widgets.toml` allows. The model may add an optional `style` (buttons, chips or dropdown) to a field. It is ignored unless `allow_style_hint = true` in `widgets.toml` (the model used it too often and chose a dropdown for two short options); when honoured it is only a suggestion, used if the page can draw it, the config allows it and it fits (buttons need a one-field form, few options and short labels). A one-field choice also gets an "other" box to type another answer, so a wrong option list never traps the user. A choice answer is checked against its options before the model sees it, unless the form has an "other" box. Every form names the basic catalog; only the `Select` is tagged as ours.
- `ask_agent/widgets.toml`: which widgets may be used (`allow`, `"all"` or a list of `text, dropdown, buttons, chips, chart, table, stats`), the thresholds for buttons, and `allow_other`. A widget is used only if the page can draw it and the file allows it. Set `ASK_WIDGETS_FILE` to use another file; it is read once when the agent starts.
- **Cost.** Every model call re-reads the whole start of the request, which the provider caches (a cache read costs a tenth of normal input). So the start is kept small and identical from call to call:
  - `hide_builtin_tools` (off by default) hides Deep Agents' file and subagent tools (`UNUSED_BUILTINS` in `page_support.py`), about a quarter of the start. It is off because the model then stopped asking which customer was meant and showed a table instead (forms in about 2 of 22 runs, against 18 of 24 with the tools visible). Turn it on only after checking that the agent still asks.
  - `a2ui_prompt` in `widgets.toml` is `"off"` by default: the A2UI writing guide (about 4,500 tokens) is only sent when the model may write its own free-form UI. `"lean"` sends it for only the listed `a2ui_components` and `a2ui_functions` (about 17% smaller; the rest of the guide cannot be pruned), `"full"` sends all of it. Forms, charts, tables and number cards are drawn by code and never need it.
  - `end_turn_after_widgets` (on by default) ends the turn as soon as a chart, table or number cards are drawn, instead of paying for one more call that only writes a closing line. The prompt tells the model to write its sentence in the same message as the widget call and to call every widget it needs in one step. A failed widget never ends the turn.
  - `tests/test_prompt_start.py` fails if anything that changes (user, session, time) gets into the system prompt or the tool list. Do not shrink the start below 1,024 tokens: the provider does not cache shorter requests.
  - Each turn logs one `turn usage` line with the calls, input, cached share, cache writes, output and cost. A low cached share on a warm session means the start changed.
- `ask_agent/catalog.py` and `ask_catalog.json`: the page's own catalog, which holds only Chart, Table, Stat and Select, kept here as a file and loaded with `Catalog.from_json` (the A2UI guide "How to Define a Catalog" does it this way). A surface names the basic catalog as its default and each of our components carries `@catalogId` (`custom()`), so the basic components are not repeated. Tests check every widget message against this file. The file is written from the page's own export: after changing ask-ui `src/catalog.ts`, run `./commands.sh catalog` in ask-ui. A test there fails if the file is out of date.
- `ask_agent/reply.py`: turns the model's text into chat text and A2UI messages.
- `ask_agent/app.py`: the FastAPI app with `POST /turn`. `server.py` builds it with the real agent.

## Run it

```
uv run uvicorn ask_agent.server:app --port 9000
uv run pytest
```

Model settings (Azure through LiteLLM) are environment variables, see the example env file at the repo root. LiteLLM looks for an env file in the working folder and its parents when it is imported, so a real env file at the repo root is picked up without any flag. That also means any run from this repo can make real, billed model calls. The tests use a scripted model and make none.

`ASK_USER_NAME` sets the name the `user_name` tool returns (default is hard-coded in `server.py` until sign-in provides it). `ASK_USER_ID` sets the `user_id` recorded in LangSmith trace metadata (default `demo-user`, also hard-coded until sign-in provides it).

## The route

`POST /turn` with `{"session_id": "...", "message": "...", "renderer_capabilities": {...}}`. The message is the user's text, or the JSON text of an A2UI action message (a button click). `renderer_capabilities` is optional: what the page can draw this turn, in the A2UI shape `{"1.0": {"supportedCatalogIds": [...]}}` (checked with the SDK's own model; a wrong shape gets a 422). The spec scopes capabilities to one message, so the page sends them every turn. The agent reads the catalog ids, writes them to the trace metadata (`a2ui_catalogs`, as `basic` and `ask`) and to the log (`catalogs=basic,ask`), and adapts every turn (`capabilities.py`, `page_support.py`). Both catalogs, or nothing sent: everything, as before. Only `basic`: the chart, table and stats tools are hidden and the prompt says so; a choice is drawn as buttons or chips instead of a dropdown. Neither (an unknown catalog, or an empty list): the form tool is hidden too and the model answers in plain text. Our widgets sit inside basic Card, Row and Column, so `ask` alone counts as neither. A turn without the field is treated as "not sent", not as "no A2UI". The `session_id` is the conversation id: it keeps one memory per session (in memory, so it is lost on restart). The reply is a stream of server-sent events: `text`, `a2ui`, `error`, then `done`.
