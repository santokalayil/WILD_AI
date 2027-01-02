# Building Your Own A2UI Widgets: Charts, Tables, Stat Cards and a Dropdown

> Sources: this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md) projects; A2UI v1.0 basic catalog guide, collected 2026-12-28; A2UI v1.0 protocol specification, collected 2026-12-25; CopilotKit generative-ui README and AG-UI Dojo post, collected 2026-12-29
> Raw: [A2UI basic catalog guide (excerpt)](../../raw/agent-building/a2ui-basic-catalog-guide-excerpt.md); [A2UI protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md); [Coloured text in agent-UI demos](../../raw/agent-building/2026-12-29-coloured-text-in-agent-ui-demos.md)
> Updated: 2027-01-02

## Overview
The A2UI basic catalog is small on purpose. It has no chart, no table, no stat card and no dropdown, so an agent that wants to show numbers or offer a pick-list needs components of its own. A2UI allows this: a page adds a custom catalog next to the basic one, and the agent names it in `createSurface`. This article records the pattern we used in ask-ui and ask-agent for four widgets (`Chart`, `Table`, `Stat`, `Select`) and the gotchas on the way.

## What the basic catalog has
The component headings of the v1.0 basic catalog guide are Text, Image, Icon, Video, AudioPlayer, Row, Column, List, Card, Tabs, Divider, Button, TextField, CheckBox, ChoicePicker, Slider and DateTimeInput. `ChoicePicker` is the nearest thing to a dropdown, but its two display styles are a list of checkboxes or radio buttons, and a row of chips. Neither is a dropdown. See [Asking with Choices](asking-with-choices-and-capabilities.md) for how that shaped the form design.

## The page side
- **A catalog on top of the basic one.** The page builds a second catalog that holds only its own components, under its own catalog id, and registers it next to the basic one. A surface names the basic catalog as its default, and each of our components carries `@catalogId`. A surface that uses only basic components keeps working. We first built this catalog as a copy of the basic one plus ours; that repeated every basic component and made the agent's prompt bigger than it needs to be, so it was cut down (see [A2UI Custom Catalogs in Practice](a2ui-slim-catalogs-and-capabilities.md)).
- **One component is a schema and a React part.** The schema (zod) says what the agent may send. The React part reads the resolved props.
- **Keep a plain view apart from the A2UI wrapper.** The A2UI surface component cannot be rendered to a string in a test (it reads a store, and the server render fails with a missing server snapshot). Put the drawing in a plain view that takes ordinary props, test that, and test the catalog and processor separately.
- **A value the user edits is a dynamic string.** The binder gives the component the current value and a setter, so a dropdown writes into the data model exactly as a text box does, and the submit button passes it the same way.
- **The checks key is `@checks` in v1.0.** The v1.0 spec prefixes component envelope keys with `@` (`@catalogId`, `@accessibility`, `@metadata`, `@checks`). An older README snippet names it `checks`, which does not type-check against the installed v1.0 library. Spread the library's own `Checkable` shape instead of naming the key, and a required field then blocks the submit button like a text box does.
- **The host marks a required field invalid from the start.** We saw a red border on a fresh form. We show the red only after the user has touched the field (observed in this project, not from the docs).
- **A chart library is most of the page's growth.** Split the page with a dynamic import if load time matters.

## The agent side
- **A tool builds the message in code and hands it over as an artifact.** The model says what to show (type, title, which keys, the rows it got from another tool). Code checks that it can be drawn, writes the `createSurface` message and returns it as the tool result's artifact, so the model never copies the numbers again. The server sends the artifacts after the sentence that introduces them.
- **Refuse what cannot be drawn.** A chart whose x key is missing from a row, a table row with a missing column, or a pie with two series is sent back to the model as a tool error, not to the page.
- **Every widget gets its own surface id.** A surface id can only be created once ([A2UI: Showing UI from an Agent](a2ui-for-agents.md)), so a second chart in the same chat would otherwise collide with the first.
- **Component ids must be plain identifiers.** The v1.0 spec enforces Unicode (UAX #31) naming rules across catalog entities, and the processor rejected `stat-1` for that reason. Use `stat_1`. Surface ids with a hyphen were accepted.
- **Agent and page must write the same catalog id.** A test reads the page's catalog file and compares. The id was first named after the chart alone and was renamed once more widgets joined it.

## Coloured text
The basic `Text` has no colour: it takes text, a variant (caption or body) and a weight, and the theme schema is empty. OpenUI's `TextContent` has none either. In CopilotKit's open-ended pattern the agent sends raw HTML, SVG or Canvas and the page shows it in a "themed, sandboxed iframe", so colour is free there. The same README names the costs: "security/performance concerns when rendering arbitrary content, inconsistent styling, and reduced portability outside the web." Its A2UI calendar demo and the six AG-UI Dojo demos are not described with any colour option. We did not find the demo someone remembered as showing coloured text, so that is unconfirmed. If we want colour, the same route as the chart widget fits: a custom text component with a small fixed set of colour names, not raw HTML.

## How far this was checked
Charts were checked with a real model once: it fetched the numbers with one tool, called the chart tool, and a fresh page load drew a bar chart. Tables, stat cards and the dropdown were checked in a real browser only against a scripted agent, which showed the table, three stat cards side by side, and a dropdown whose submit button stayed disabled until a value was chosen, and whose form locked after the answer ([Locking an Answered A2UI Form](a2ui-locking-answered-forms.md)).

One user report remains unconfirmed: a tab that was already open showed the reply text and then the page's own error that a form could not be drawn, for a chart, while a fresh load of the same page worked. The likely cause is a tab still running the old page code without the new catalog. A hard refresh is the first thing to try.

## See Also
- [Widgets Instead of Text: Why the Model Typed Tables and Drew ASCII](widgets-instead-of-text.md)
- [A2UI Custom Catalogs in Practice: Slim Catalogs, Capabilities and Three Caveats](a2ui-slim-catalogs-and-capabilities.md)
- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Asking with Choices: Who Decides the Widget](asking-with-choices-and-capabilities.md)
- [Evaluating CopilotKit's Generative UI](copilotkit-generative-ui-evaluation.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
