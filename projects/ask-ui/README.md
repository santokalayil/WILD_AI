# ask-ui

A chat page where the agent can answer with forms (A2UI) as well as text. The Python side (`ask_ui/`) is a FastAPI server that streams the agent's text and A2UI messages over server-sent events. The React side (`frontend/`) draws the A2UI surfaces with the official `@a2ui/react` renderer and posts clicks back to the server. Right now the server runs a scripted demo agent, with no LLM, so the whole loop can be tried and tested offline. A real agent plugs in by inheriting `TurnRunner` in `ask_ui/port.py`.

Status: first working slice. There is no login yet, so do not expose it publicly.

## Run it

Needs Python with `uv`, and Node with npm.

Production style, one server (FastAPI serves the built page):

```
cd frontend && npm install && npm run build && cd ..
uv run uvicorn ask_ui.server:app
```

Then open http://localhost:8000. If `frontend/dist` does not exist, only the API runs.

Development, two processes, so the page reloads when you edit it:

```
uv run uvicorn ask_ui.server:app --reload      # API on :8000
cd frontend && npm run dev                      # page on :5173, forwards /api to :8000
```

## Using a separate agent server

Without settings, ask-ui answers with its built-in demo agent. To send turns to the `ask-agent` project instead, start it (`uv run uvicorn ask_agent.server:app --port 9000` there) and set `AGENT_URL`:

```
AGENT_URL=http://localhost:9000 uv run uvicorn ask_ui.server:app
```

If the agent server is down or fails, the page shows an error message in the chat.

## Tests

```
uv run pytest                    # server
cd frontend && npm test          # transport code (no browser)
```

## How a turn works

1. The page posts `{session_id, text}` to `POST /api/agent`. A click posts `{session_id, renderer_message}` with the A2UI action.
2. The server streams events: `text`, `a2ui` (a wire message for the renderer), `error`, then `done`.
3. A click comes back as an `action` message, which the server hands to the agent as the next user message.

The transport code (`frontend/src/session.ts`) has no React or A2UI imports. Only `frontend/src/a2ui.ts` and `App.tsx` know about the renderer, so a different view layer can replace them later.

## Known limits

- Only v1.0 of the A2UI protocol is used. The official React renderer is a web one, so this does not run in React Native yet.
- `npm audit` reports a high-severity `zod` issue (memory use on oversized collections) through `@a2ui/react` and `@a2ui/web_core`, which pin zod 3.x. Do not run `npm audit fix --force`: it downgrades `@a2ui/react` to 0.8.0.
- Not tried with a real model yet, only the scripted demo agent.
