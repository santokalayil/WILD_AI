# The ask-* Stack: Decisions and Reasons

> Sources: this repo's [ask-wiki](../../projects/ask-wiki/README.md), [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md) projects; A2UI v1.0 protocol specification, collected 2026-12-25
> Raw: [A2UI protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md); [A2UI community renderers](../../raw/agent-building/a2ui-community-renderers.md)
> Updated: 2026-12-25

## Overview
Three small projects in this workspace fit together: ask-wiki answers questions from a wiki, ask-agent runs a Deep Agent as a server, and ask-ui is a chat page that can draw the agent's forms. This article records what was chosen and why, so the choices are not re-argued.

## Decisions
| Decision | Why |
|---|---|
| Hide each agent behind a small port (an abstract class) and add engines as adapters: Claude Agent SDK and Deep Agents with LiteLLM for ask-wiki; `Agent` in ask-agent; `TurnRunner` in ask-ui | Another model or engine can be plugged in later without touching the callers. Adapters inherit the port explicitly, so a missing method fails early. |
| Run the agent as its own server, with the page talking to it over plain HTTP and server-sent events (`POST /turn`) | The page and the agent can run, deploy and change separately. A2UI is transport-agnostic, so it does not force a choice, and this was the simplest production-style option. |
| Keep a demo agent inside ask-ui, used when no agent URL is set | The whole loop can be tried and tested offline, with no model calls. |
| Build for the web first, with the official React renderer | It is a web renderer, so it does not run in React Native yet. The only listed community React Native renderer lists v0.8, not v1.0. See [A2UI Versions and Renderers](a2ui-versions-and-renderers.md) before planning an app. |
| One FastAPI server serves the built page and the API in production; Vite's dev server forwards `/api` while developing | One process to run and no cross-origin set-up. |
| Keep the agent's parts under the same names as the scratch notebook (`llm`, `context`, `tools`, `atoui`) | The author can compare the notebook and the project line by line while learning. |
| Hard-code a demo user name and id in the server until sign-in provides them | There is no login yet; the id must stay opaque and out of trace labels' name field. |

## Operational notes
- LiteLLM loads an env file from the working folder and its parents when it is imported, so a real env file at the repo root is picked up without any flag. Any run from this repo can therefore make real, billed model calls. Tests use a scripted model.
- A running server does not reload. Restart it after editing its code or tool fixtures.
- ask-ui's frontend packages pin zod 3, and `npm audit` flags a high-severity zod issue through them. Do not run `npm audit fix --force`, which downgrades the A2UI React package. Forcing a newer zod broke the page when we tried it.
- Not done yet: streaming tokens, sign-in, and a key between the page and the agent server.

## See Also
- [A2UI Versions and Renderers](a2ui-versions-and-renderers.md)
- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Asking the User with Forms](asking-the-user-with-forms.md)
- [LangSmith Ids and Metadata](langsmith-ids-and-metadata.md)
