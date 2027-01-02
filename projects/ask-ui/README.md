# ask-ui

A chat page where the agent can answer with forms (A2UI) as well as text. The React side (`frontend/`) speaks AG-UI and draws the A2UI surfaces with the official `@a2ui/react` renderer. The Python side (`ask_ui/`) is a small FastAPI server that serves the built page and relays the page's AG-UI requests to an agent server (the `ask-agent` project) without changing them. The agent server needs to be running; to try the page without a model, start it with `ASK_AGENT_DEMO=1` (a scripted demo agent).

Status: first working slice. There is no login yet, so do not expose it publicly.

## Run everything

The app is two servers: the agent (`ask-agent`, port 9000) and this page with its relay (port 8000). Commands from the repo root.

First time only:

```
cd projects/ask-agent && uv sync
cd ../ask-ui && ./commands.sh install && ./commands.sh build
```

Every day, with the real agent (two terminals, the agent first):

```
cd projects/ask-agent && uv run uvicorn ask_agent.server:app --port 9000    # terminal 1
cd projects/ask-ui && ./commands.sh run                                      # terminal 2
```

Then open http://localhost:8000. The real agent needs your model settings in the environment. Without a model, one terminal is enough, because `./commands.sh demo` starts the scripted demo agent on :9000 and the page on :8000 together.

While changing the page, `./commands.sh dev` serves it with live reload on :5173 (open that one; start the agent as above), and `./commands.sh build` rebuilds what :8000 serves. `AGENT_URL=http://host:port ./commands.sh run` points the page at an agent somewhere else. `./commands.sh help` lists every command.

Stop a server with Ctrl+C. If a port says "address already in use", an earlier copy is still running; stop it by port:

```
lsof -ti tcp:8000 -sTCP:LISTEN | xargs kill
lsof -ti tcp:9000 -sTCP:LISTEN | xargs kill
```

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

## The agent server

The relay sends every run to the agent server at `AGENT_URL`, by default `http://localhost:9000`, where `ask-agent` runs when started as in its README. To use another address:

```
AGENT_URL=http://localhost:9001 uv run uvicorn ask_ui.server:app
```

To try the page without a model, start the agent server in demo mode (`ASK_AGENT_DEMO=1 uv run --no-env-file uvicorn ask_agent.server:app --port 9000` in `ask-agent`) and then ask-ui as above. If the agent server is down or fails, the page shows an error message in the chat.

## Tests

```
uv run pytest                    # server
cd frontend && npm test          # transport code (no browser)
```

## How a turn works

1. The page runs the agent with `@ag-ui/client`: a run input with the thread id (the session id), the message history, and one `context` entry saying what the page can draw (`A2UI renderer capabilities`, built by the page library's `getRendererCapabilities`: catalog ids only, no inline catalogs). It is sent with every run, because the spec scopes it to one message.
2. `POST /api/ag-ui` on the relay passes the body to the agent server's `POST /ag-ui` and the answer back, whatever its status (the agent's own 422 for a run input it cannot use reaches the page). It answers 502 with a fixed sentence when the agent cannot be reached. Only the body and the `accept` header are forwarded, so cookies and credentials the browser sent never reach the agent.
3. The answer is a stream of AG-UI events: text messages written in pieces, steps (the status line above the box), A2UI screens as `ACTIVITY_SNAPSHOT` events, and a question for the user as a run that finishes with an interrupt. The page applies each snapshot's new operations once (a snapshot repeats the whole surface), matches a click to the open question by the surface id the agent puts in the interrupt, and sends one resume only when every open question has an answer or a skip. A click with nothing open goes to the agent as the next user message.

Page settings live in `frontend/src/config.ts`. `staggerWidgets` (on by default) fades widgets in and, when several arrive together (say three charts in one turn), shows them one after another about a quarter of a second apart. It is only for the eye: they are all there already. To turn it off without a rebuild for one visit, open the page with `?stagger=off` (`?stagger=on` turns it on); to change the default, edit `config.ts`. It is also off when the system asks for reduced motion. `progress` says where what the agent is doing goes: `inline` (the default) puts one block inside each turn, just above that turn's answer or widget, open and live while the agent works and folded to one line ("Worked on this · 3 steps · reasoning summary") when it is done, and it stays in the chat; `bottom` is the older single box above the message box, reset on each question; `off` shows nothing. Open the page with `?progress=bottom` or `?progress=off` for one visit. `showReasoning` (on by default) is separate: it shows the model's reasoning summary, in the block (or the bottom box) when the agent sends one, and `?reasoning=off` hides it. The relay needs no setting for it: it passes `REASONING_*` events on like any other. `showToolCalls` (on by default) shows a list of the turn's tool calls inside its block: each is a folded row (the tool's name, and the sub-agent run that made it), and opened it shows the arguments and the result as plain text, which can be customer data. `?calls=off` hides it for one visit; it needs `progress=inline`. The agent can also stop sending calls or only their results (`tool_calls`, `tool_results` in its `widgets.toml`), and a call the agent sends again when a paused run resumes keeps its one row. **Who says what:** a sub-agent's words, reasoning and steps arrive marked with its run (AG-UI `subagentRunId`, announced by `SUBAGENT_STARTED` with the agent's name). A sub-agent's words show as their own message with its name and icon above it, and the reasoning blocks are listed under the name of who thought them (the main agent is "Agent"). When one sub-agent runs more than once in a turn, its runs are numbered ("sales-analyst #1", "#2"); `frontend/src/speakers.ts` keeps the run ids and does the numbering. The question each run was asked comes in the start event's `metadata.task` (AG-UI has no field for it; `description` is what the sub-agent is for) and is shown next to the name. Each step line has an icon for its kind (`metadata.kind` on the step: `tool`, `subagent`, `model`, `update`; none gets a dot). The icons are drawn in `frontend/src/Icon.tsx`, with nothing to load. **Layout and look:** the Settings tab has a picker for each. The layout (`frontend/src/layout.ts`) puts the tabs in a strip at the left on screens 900 px wide and up (Automatic, the default, and Side rail) or keeps the bottom dock (Bottom dock); narrower screens always use the dock, so a phone never changes. The choice is kept in the browser, and `?layout=auto|rail|dock` sets it for one visit. The rules are in one marked block in `frontend/src/theme.css`.

The transport code has no React or A2UI imports: `frontend/src/session.ts` holds the two interfaces the view layer and the transport agree on (`SessionHandlers` and `Session`), and `frontend/src/agui.ts` (class `AguiSession`) is the transport. Only `frontend/src/a2ui.ts` and `App.tsx` know about the renderer, so a different view layer can replace them later.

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
