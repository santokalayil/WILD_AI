# Evaluating CopilotKit's Generative UI

> Sources: CopilotKit documentation (standard catalog, runtime, adopt-from-A2UI, transports and custom AG-UI agent pages), collected 2026-12-28
> Raw: [CopilotKit generative UI docs (excerpts)](../../raw/agent-building/copilotkit-generative-ui-docs.md)
> Updated: 2026-12-30

## Overview
CopilotKit ships the largest ready-made set of A2UI components we found: a standard catalog of 69 components that an agent already knows how to use, including a table, a chart and several choice inputs. We looked at taking it for ask-ui and decided to keep our own stack and build the few widgets we need ourselves. This article records what it offers, what it requires, and why that was the call, so the choice is not re-argued from scratch.

## What it offers
- The standard catalog holds 69 components. The 18 components of the A2UI 1.0 basic catalog are in it under their A2UI names; the rest extend it. The groups are layout, text, inputs, data, media, feedback and overlay, and composites.
- Data components include `Table`, `List`, `Chart` and `Map`. Inputs include `Select`, `SegmentedControl` and `ChoicePicker`. The React `Chart` draws with `recharts`.
- You can drop components you do not need with `omit`, because every component makes the prompt a little longer, and swap one for your own with `overrides`.
- It can export the catalog definition as JSON (`exportA2UICatalog`), and it lists catalog ids in the capabilities the run carries.

## What it requires
- **Its own provider and runtime.** The page wraps itself in CopilotKit's provider with a runtime URL. When a run carries the catalog, the runtime adds a `render_ui` tool and a short guide to the agent. A second transport lets the agent write the UI inside its markdown reply instead. For a LangChain Python agent, the docs say to add `CopilotKitMiddleware`.
- **A TypeScript runtime unless you pay for Intelligence.** TypeScript is the only runtime that can run without CopilotKit Intelligence. The Python, Go, Ruby and .NET runtimes require an Intelligence project and a server-side API key and have no in-memory runner. A Python agent can stay behind a TypeScript runtime, which reaches it as a remote AG-UI agent over HTTP.
- **Direct connections are for development.** Connecting the page straight to an AG-UI agent without the runtime is described as not recommended for production.

## Maturity and limits
- The integration is experimental. It implements A2UI 1.0 as of a spec revision dated October 2026, and CopilotKit notes that upstream still calls 1.0 a candidate, so its support table can change. This matches the dispute recorded in [A2UI Versions and Renderers](a2ui-versions-and-renderers.md).
- Renderer function calls (`callRendererFunction`) are rejected in this version.
- Several catalogs in one surface are only partly supported: a component name comes from one catalog only.
- The standard components render DOM, so React Native has no standard catalog yet.

## Decision
We did not adopt it. Taking it would replace our server-sent-events route (since replaced by AG-UI without CopilotKit), the page's session code, the `ask_user` form flow and the form lock with CopilotKit's runtime path, and would add a Node process in front of the Python agent. Instead we build the widgets we need ourselves, keeping CopilotKit's prop names (`data`, `xKey`, `series`, `chartType` for the chart) so a later swap stays easy. See [Building Your Own A2UI Widgets](own-a2ui-widgets.md).

## See Also
- [Building Your Own A2UI Widgets](own-a2ui-widgets.md)
- [A2UI Versions and Renderers](a2ui-versions-and-renderers.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
