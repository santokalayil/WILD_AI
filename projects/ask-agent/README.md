# ask-agent

The agent server behind ask-ui. It runs the agent and streams its replies (text and A2UI forms) over server-sent events from `POST /turn`. ask-ui talks to it over HTTP, so the agent and the page can run, deploy and change separately.

Status: the Deep Agent (the same one as in the scratch notebook) answers through `SanAgent`. Streaming tokens, a retry on bad A2UI text and sign-in are not done yet.

## Layout

- `ask_agent/llm.py`, `context.py`, `tools.py`, `atoui.py`: the agent's parts, same names as the notebook.
- `ask_agent/san_agent.py`: the Deep Agent assembled as in the notebook (`build_agent`), plus `SanAgent`, the class that plugs it into the `Agent` port (`port.py`).
- `ask_agent/ask_chart.py`: the `show_chart` tool. The model gives a chart type, a title and the rows it got from a tool (`get_sales` has made-up monthly sales); code checks that the chart can be drawn and writes the A2UI message. The message travels as the tool result's artifact, so the model never copies the numbers again. Its catalog id must equal the one in ask-ui `src/catalog.ts` (a test compares them).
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

`POST /turn` with `{"session_id": "...", "message": "..."}`. The message is the user's text, or the JSON text of an A2UI action message (a button click). The `session_id` is the conversation id: it keeps one memory per session (in memory, so it is lost on restart). The reply is a stream of server-sent events: `text`, `a2ui`, `error`, then `done`.
