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

1. The page posts `{session_id, text, renderer_capabilities}` to `POST /api/agent`. A click posts `{session_id, renderer_message, renderer_capabilities}` with the A2UI action. `renderer_capabilities` is what the page can draw, built by the page library's `getRendererCapabilities` (catalog ids only, no inline catalogs) and sent with every message, because the spec scopes it to one message. The server checks its shape (422 if wrong) and passes it on to the agent.
2. The server streams events: `status` (what the agent is doing, shown as a line above the box), `text_delta` (`{id, text}`: pieces of one message, appended to the bubble with that id), `text` (a whole message), `a2ui` (a wire message for the renderer), `error`, then `done`. The relay passes them on as the agent sends them. A server that does not know `status` or `text_delta` (an older ask-ui against a newer agent) drops them, so restart both together.

Page settings live in `frontend/src/config.ts`. `staggerWidgets` (on by default) fades widgets in and, when several arrive together (say three charts in one turn), shows them one after another about a quarter of a second apart. It is only for the eye: they are all there already. To turn it off without a rebuild for one visit, open the page with `?stagger=off` (`?stagger=on` turns it on); to change the default, edit `config.ts`. It is also off when the system asks for reduced motion.
3. A click comes back as an `action` message, which the server hands to the agent as the next user message.

The transport code has no React or A2UI imports: `frontend/src/session.ts` holds the two interfaces the view layer and the transport agree on (`SessionHandlers` and `Session`), and `frontend/src/agui.ts` is the transport. Only `frontend/src/a2ui.ts` and `App.tsx` know about the renderer, so a different view layer can replace them later.

### The AG-UI route (the move to AG-UI)

When `AGENT_URL` is set there is also `POST /api/ag-ui`: a plain pass-through to the agent server's `POST /ag-ui`. The page and the agent both speak AG-UI, so the relay translates nothing and keeps nothing. It sends the body on and the answer back, whatever its status (the agent's own 422 for a run input it cannot use reaches the page), and answers 502 with a fixed sentence when the agent cannot be reached. Only the body and the `accept` header are forwarded, so cookies and credentials the browser sent never reach the agent. Without `AGENT_URL` (the demo agent) the route does not exist, because the demo agent does not speak AG-UI.

The page reads that stream with the `@ag-ui/client` package (`frontend/src/agui.ts`, class `AguiSession`). It is the only transport: there is no page setting to choose another. `AguiSession` applies each A2UI snapshot only once (a snapshot repeats the whole surface), matches a click to the open question by the surface id the agent puts in the interrupt, and sends one resume only when every open question has an answer or a skip.

## Charts, tables and stat cards

`src/catalog.ts` makes a second catalog next to the basic one. It holds only our own components, `Chart`, `Table`, `Stat` and `Select`, and repeats none of the basic ones, so the agent's prompt does not carry them twice. A surface names the basic catalog as its default and each of our components carries `@catalogId`. The agent keeps the same catalog as a file, `ask-agent/ask_agent/ask_catalog.json`; `./commands.sh catalog` rewrites it from the page's own export, and a test (`src/catalog.test.ts`) fails when the two differ. `Chart` is a bar, line or pie drawn with `recharts`; its numbers are also written out in a table under it. The basic A2UI catalog has no chart. CopilotKit's standard catalog has one, but it comes with CopilotKit's own provider and runtime, so we did not take it. The `Chart` props (`data`, `xKey`, `series`, `chartType`) follow CopilotKit's, to make a later swap easier.

`Table` (`columns`, `rows`) scrolls sideways when it is wider than the chat. `Stat` (`label`, `value`, `note`) is one headline number; several sit side by side in a basic-catalog `Row`. `Select` is a dropdown for the agent's forms (the basic catalog has none: its `ChoicePicker` is checkboxes or chips). Its value is a plain string bound to the data model, like a `TextField`, and it blocks the submit button until something is chosen. We build more components ourselves when we need them, with CopilotKit's prop names, and keep their full catalog as a later option.

## Tabs and the architecture picture

`src/main.tsx` puts the chat and the "How it works" pictures (the architecture diagram and a step-by-step explainer) behind two tabs. The tab layer (`src/shell/`) and the picture (`src/diagram/`) are separate from the chat: `App.tsx`, `session.ts`, the A2UI code and the Python server do not know about them. The picture is a plain file, `public/diagrams/architecture.svg`, which is checked in. It is drawn by the separate `ask-diagrams` project (OpenPencil, build time only); to change it, edit the diagram there and run `./commands.sh to-ask-ui` in `ask-diagrams`, then `./commands.sh build` here. Both tabs stay mounted, so switching tabs does not lose the conversation.

## Known limits

- Only v1.0 of the A2UI protocol is used. The official React renderer is a web one, so this does not run in React Native yet.
- `npm audit` reports a high-severity `zod` issue (memory use on oversized collections) through `@a2ui/react` and `@a2ui/web_core`, which pin zod 3.x. Do not run `npm audit fix --force`: it downgrades `@a2ui/react` to 0.8.0.
- Tables, stat cards and the dropdown were checked in a real browser only with a scripted agent, not with a real model. Charts were checked once with the real model.
- The built page is over 500 kB after minification (recharts is most of the growth). Split it with a dynamic import if load time matters.
