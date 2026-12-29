# The ask-* Stack: Decisions and Reasons

> Sources: this repo's [ask-wiki](../../projects/ask-wiki/README.md), [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md) and [ask-diagrams](../../projects/ask-diagrams/README.md) projects; A2UI v1.0 protocol specification, collected 2026-12-25
> Raw: [A2UI protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md); [A2UI community renderers](../../raw/agent-building/a2ui-community-renderers.md); [OpenPencil diagram spike results](../../raw/design-tools/2026-12-29-openpencil-diagram-spike-results.md); [ask-agent cost and prompt caching](../../raw/agent-building/ask-agent-cost-and-prompt-caching.md)
> Updated: 2026-12-29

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
| Build the few extra widgets ourselves (chart, table, stat card, dropdown) on our own catalog, and do not adopt CopilotKit's runtime and catalog now | Its catalog needs its provider and a TypeScript runtime in front of the Python agent, and it is experimental. See [Evaluating CopilotKit's Generative UI](copilotkit-generative-ui-evaluation.md) and [Building Your Own A2UI Widgets](own-a2ui-widgets.md). |
| The model says what to ask (field, options); code decides how to draw it | Predictable, testable and free, and the model cannot wire it wrong. See [Asking with Choices](asking-with-choices-and-capabilities.md). |
| The agent must not assume the page's catalog: the page sends its capabilities each turn, and a configuration file says what is allowed (built: the page sends its capabilities, the agent narrows its tools and prompt to them, and `widgets.toml` says what is allowed) | The agent should work with any client, and fall back when a widget is not supported. See [Asking with Choices](asking-with-choices-and-capabilities.md). |
| The model says what to ask and code picks the widget: buttons for a few short options in a one-field form, else a dropdown, else chips, else a text box, with an "other" box on a one-field choice; the model's optional style hint is ignored unless the config turns it on | Predictable, testable and free, and a model that writes widgets itself can wire them wrong. When the model could suggest a style it often picked a dropdown for two short options. The thresholds and the allowed widgets live in a config file. See [Asking with Choices](asking-with-choices-and-capabilities.md). |
| Use a slim custom catalog (only our own components) held by the agent as a file, and have the page advertise catalog ids only, instead of sending the whole catalog inline each turn (built and checked in a browser; the page sends its ids every turn) | Sent inline, the full catalog was rejected by the SDK, doubled the prompt and was about 61 KB per turn; the A2UI guides describe the slim catalog plus ids as the production route. See [A2UI Custom Catalogs in Practice](a2ui-slim-catalogs-and-capabilities.md) |
| Keep the start of every model request small and identical: send the A2UI writing guide only when the config asks for it, and end the turn once a widget is drawn. Deep Agents' unused tools stay visible | The provider caches the start at a tenth of the price, yet every call still re-reads it, so cost follows its size and the number of calls. The same five turns went from $0.001295 to $0.000635. Hiding the unused tools saved little and made the model stop asking which customer was meant. See [ask-agent Cost](ask-agent-cost-and-prompt-caching.md). |
| Hard-code a demo user name and id in the server until sign-in provides them | There is no login yet; the id must stay opaque and out of trace labels' name field. |
| Draw diagrams in a separate build-time project, `ask-diagrams`, that writes SVG files into a folder it is told, and check the SVGs into ask-ui | OpenPencil's CLI adds high-severity `npm audit` findings (`pptxgenjs`, then `image-size`), so keeping it out of the page's manifest leaves the page's audit as it was; `ask-diagrams` clears them with an npm override. The page needs no Node tool to build, and neither project imports the other. See [OpenPencil](../design-tools/openpencil.md). |
| Make the AG-UI comparison interactive with one OpenPencil drawing per view, and on the table view an invisible button over each row of the drawing | OpenPencil's SVG has no ids on shapes, so the page cannot highlight a shape inside it. Fixed row heights let a percentage-placed button match a row exactly, the buttons are real buttons (keyboard and screen reader friendly), and a test reads the SVG so the page and the drawing cannot drift apart. The comparison itself is not a decision to adopt AG-UI: see [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md). |
| Show where AG-UI, A2UI, A2A and MCP sit as a second interactive picture, with A2UI drawn as a payload that rides inside the links and not as a layer | The documentation says A2UI can travel over A2A, AG-UI and other transports, so a chain would mislead. One OpenPencil drawing with fixed band positions, a spotlight and a button over each band, and a test that reads the drawing, reuse the pattern of the AG-UI comparison. See [Where AG-UI, A2UI, A2A and MCP Sit](agent-protocol-map.md). |
| Put the chat and the pictures behind tabs in their own layer (`shell/` and `diagram/`), joined only in `main.tsx`, with every panel kept mounted and the inactive ones hidden | The chat code (`App`, session, A2UI) stays as it was. Unmounting the chat would drop the conversation and a half-typed message; a headless browser run showed the typed text survives a tab switch. |

## Operational notes
- LiteLLM loads an env file from the working folder and its parents when it is imported, so a real env file at the repo root is picked up without any flag. Any run from this repo can therefore make real, billed model calls. Tests use a scripted model.
- A running server does not reload. Restart it after editing its code or tool fixtures.
- ask-ui's frontend packages pin zod 3, and `npm audit` flags a high-severity zod issue through them. Do not run `npm audit fix --force`, which downgrades the A2UI React package. Forcing a newer zod broke the page when we tried it.
- Not done yet: streaming tokens, sign-in, and a key between the page and the agent server.

## See Also
- [A2UI Versions and Renderers](a2ui-versions-and-renderers.md)
- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Building Your Own A2UI Widgets](own-a2ui-widgets.md)
- [Evaluating CopilotKit's Generative UI](copilotkit-generative-ui-evaluation.md)
- [Asking with Choices](asking-with-choices-and-capabilities.md)
- [Asking the User with Forms](asking-the-user-with-forms.md)
- [LangSmith Ids and Metadata](langsmith-ids-and-metadata.md)
