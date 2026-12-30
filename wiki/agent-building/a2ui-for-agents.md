# A2UI: Showing UI from an Agent

> Sources: A2UI project, v1.0 protocol specification, agent integration guide and v1.0 evolution guide (collected 2026-12-25); this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md) projects
> Raw: [Protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md); [A2UI over MCP guide](../../raw/agent-building/a2ui-over-mcp-guide.md); [Agent integration guide](../../raw/agent-building/a2ui-agent-integration-guide.md); [Client integration guide](../../raw/agent-building/a2ui-client-integration-guide.md); [v1.0 evolution guide](../../raw/agent-building/a2ui-v1-0-evolution-guide.md); [Issue 4621: Express prompt and surface updates](../../raw/agent-building/a2ui-issue-4621-express-prompt-update.md)
> Updated: 2026-12-30

## Overview
A2UI is a protocol in which an agent describes a user interface as JSON messages and a renderer on the client draws it with its own components. The agent never ships HTML or code. We use protocol v1.0, the Python agent SDK on the server and the official React renderer in the browser. This article is the working summary: the message loop, how a model writes A2UI, and the rules that kept our chat app from breaking.

## The loop
- The agent sends messages: `createSurface` (start a UI region), `updateComponents`, `updateDataModel`, and `deleteSurface` ("Explicitly removes a surface and its contents from the UI").
- The user acts, and the renderer sends back an `action` message. It carries the event `name`, the `surfaceId` where it happened, the `sourceComponentId`, a timestamp and an optional `context` of key-value parameters.
- The protocol is transport-agnostic: it defines the message shapes, not how they travel. We send them inside AG-UI `ACTIVITY_SNAPSHOT` events from a plain HTTP route; until the move to AG-UI they went over our own server-sent events stream (see [Moving Our Agent to AG-UI](moving-to-ag-ui.md)).

## How the model writes A2UI
The agent SDK's default inference format is called Express. It makes the model write compact blocks inside `<a2ui>` tags, which the SDK compiles into validated A2UI messages. The server side is:
1. Build a generator with the catalog, and make a processor from it. The processor gives you a `prompt_snippet` to append to the system prompt, so the model learns the syntax.
2. Open a stream on the processor, feed it the model's text, and read back text parts and A2UI parts. Invalid A2UI raises an error you can catch.

## State rules that mattered
- The guide separates two cases. When session state is reused across turns, the model should pass `update=true` to change an existing surface. If each chat turn makes an independent surface, "omit the session state so every response validates from an empty state".
- We chose the second. Each reply is checked by a fresh processor with no state ([reply.py](../../projects/ask-agent/ask_agent/reply.py)). The tests show the consequence: the same surface id twice is fine because each reply is checked alone, and an update to a surface that was never created raises an error ([test_reply.py](../../projects/ask-agent/tests/test_reply.py)).
- Our system prompt still tells the model to give every surface a new unique id and never to use `update=true`, so the page never has to merge two surfaces with one id ([san_agent.py](../../projects/ask-agent/ask_agent/san_agent.py)).

## A gap in the generated prompt
The Express prompt the SDK generates teaches one way to write a surface: `surface(id)` followed by `root = ...`, which compiles to a create. A community issue (4621) points out that the prompt never says how to change a surface that is already shown. When a model answers an action by writing the same form under the same id, the whole answer is rejected with an integrity error saying the surface already exists. The Express document describes two ways to change a surface: `update=true`, or defining components without `root`. The issue says the prompt mentions neither, and the issue page showed it as done through pull request 4692. A model on an older SDK can still hit this trap, which is why our prompt tells the model to use a new id each time.

## Buttons, checks and wiring
- A Button can define `@checks`. The spec says that if any check fails, "the button is automatically disabled", which is how an empty required field blocks a submit.
- A button's `action.event.context` decides what the agent gets back. A form whose button sends nothing returns an empty answer even when the user typed something. See [Asking the User with Forms](asking-the-user-with-forms.md) for how that failed live and what we did about it.

## Templates for tool-driven UI
The A2UI guide for MCP servers describes a lighter pattern for UI that a tool produces. The server publishes static layout templates once, as `a2ui://` resources, and each tool call returns only `updateDataModel` messages with new values. The component tree is not repeated on every call. The same guide says to validate server payloads against the target catalog with the agent SDK before serving them. This is the same idea as building a form in code instead of asking the model to write it.

## Where it runs
The official React renderer is a web one, so this does not run in React Native yet (stated in the [ask-ui README](../../projects/ask-ui/README.md)). The client guide covers other renderers, including Flutter, Lit, Angular, SwiftUI and Jetpack Compose. Renderers differ in which protocol versions they support, so see [A2UI Versions and Renderers](a2ui-versions-and-renderers.md) before choosing one.

## See Also
- [A2UI Versions and Renderers](a2ui-versions-and-renderers.md)
- [Locking an Answered A2UI Form](a2ui-locking-answered-forms.md)
- [Asking the User with Forms](asking-the-user-with-forms.md)
- [Building Your Own A2UI Widgets](own-a2ui-widgets.md)
- [Asking with Choices](asking-with-choices-and-capabilities.md)
- [The ask-* Stack](ask-stack-decisions.md)
