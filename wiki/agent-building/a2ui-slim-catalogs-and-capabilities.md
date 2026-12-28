# A2UI Custom Catalogs in Practice: Slim Catalogs, Capabilities and Three Caveats

> Sources: A2UI documentation, "How to Define a Catalog", collected 2026-12-28; A2UI documentation, client integration guide, v1.0 evolution guide and v1.0 protocol specification, collected 2026-12-25 to 2026-12-28; our own spike with the installed A2UI page library and Python SDK, run 2026-12-28
> Raw: [A2UI guide: How to Define a Catalog (excerpt)](../../raw/agent-building/a2ui-defining-a-catalog-excerpt.md); [Slim catalog spike: our own run output](../../raw/agent-building/slim-catalog-spike-results.md); [A2UI client integration guide](../../raw/agent-building/a2ui-client-integration-guide.md); [A2UI v1.0 evolution guide](../../raw/agent-building/a2ui-v1-0-evolution-guide.md); [A2UI protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md); [A2UI SDK source (inline catalogs)](../../raw/agent-building/a2ui-sdk-inline-catalog-source.md)
> Updated: 2026-12-28

## Overview
We wanted the agent to learn what the page can draw from the page itself, so nothing about the page's widgets is hardcoded in the agent. The spike showed this works, but the first way we tried it, sending the page's whole catalog as an inline catalog every turn, hit three problems: the SDK rejects the export, the prompt doubles, and the message is large. The A2UI documentation has a standard answer to all three: keep the custom catalog small (only your own components), give the agent its schema as a file, and have the page advertise catalog ids only. The slim catalog was verified end to end on the page library and the Python SDK in our spike, and is now built into ask-agent and ask-ui and checked in a headless browser. Sending the page's catalog ids to the agent each turn is not built yet.

## What we tried
The page already had one "ask" catalog: a copy of the basic catalog plus our four own components (Chart, Table, Stat, Select). We asked the page library to export that catalog as an inline catalog, and gave the result to the Python SDK as the renderer's capabilities, with `accepts_inline_catalogs=True`. The SDK then made the page's components part of the prompt. That is the dynamic path: the agent's prompt follows what the page says it can draw.

## The three caveats
1. **The SDK rejects the export.** The page's export has 22 components and 14 functions. The SDK refused it because the function `openUrl` is marked as needing a user gesture but the export does not say who may call it. The protocol says a catalog that sets that flag with any caller other than `rendererOnly` "is rejected at catalog load time", so the SDK is right and the page's export is missing a field. Adding `"allowedCallers": "rendererOnly"` to that function made the SDK accept it.
2. **The prompt more than doubles.** With only the basic catalog the prompt is 20,698 characters; with the full export it is 42,839. The reason is that our ask catalog repeats all 18 basic components, so the model reads each of them twice.
3. **The message is big.** The whole inline export is 61,400 bytes, sent with every turn. Ids only is 143 bytes.

A fourth, smaller trap: a slim catalog that we wrote by hand and that kept the basic component list failed with `unresolvable local $ref '#/components/Text'`. The page's own export of a slim catalog did not have that problem.

## How the documentation avoids all three
- **Keep the custom catalog to your own components.** The guide says that in v1.0 your catalog "works alongside the built-in basic catalog", so you keep the standard layout widgets (Column, Row, Text, Button) and "define only the custom widgets unique to your app". Its example catalog holds one component. Components from the two catalogs mix on one surface by tagging each custom component with `@catalogId`. This removes the doubled prompt (caveat 2).
- **Give the agent the schema as a file, advertise ids only.** The guide says to write a standalone `catalog.json` "when your backend agent and client app use different languages", which is our case (Python agent, TypeScript page). The agent loads it with `Catalog.from_json` and passes it to the generator next to the basic catalog; the generator puts the schema in the prompt and validates the model's output against it. The client guide then says to keep `includeInlineCatalogs` at its default `false` in production when the agent already holds matching `catalogId` schemas, and to turn it on only while prototyping. This removes the large message (caveat 3).
- **The `openUrl` problem disappears with either of the above.** It only appears when the basic catalog's functions travel inline. Ids only never sends them. A slim catalog has no functions of its own (0 in our export), so even sending it inline is safe. If the full export ever has to be passed, setting `rendererOnly` on those functions on the agent side works (caveat 1).

## What the spike measured with a slim catalog
- The page library built a slim catalog of our four components with `new Catalog(id, '1.0', components, functions)` and exported it: 4 components, 0 functions, 2,517 bytes, and its `anyComponent` lists only those four.
- The agent can hold the same thing as a file: 6,354 bytes, loaded by `Catalog.from_json`. With the basic and slim catalogs active the prompt is 24,330 characters, instead of 42,839 with the repeated catalog.
- The SDK narrows its catalogs to what the client lists. A client that lists only the basic id gets the 20,698-character prompt with no Chart. A client that lists only the ask catalog gets 9,626 characters. A client that lists an id the agent does not hold gets `A2uiCatalogError: No client-supported catalog found on the agent side`, which the agent can catch and answer with plain text.
- The model does not need to write catalog ids. With two catalogs the prompt tells it that each component is found by name in whichever catalog defines it, and to add `catalogId` only when two catalogs share a name. The compiled output has no catalog on the surface and every component carries its own `@catalogId`.
- On the page, a surface created with the basic catalog as default and a `Stat` tagged with the ask catalog id was processed with no error. The same surface without the tag also processed and found the `Stat`, although the spec says a component's own tag or the surface's default catalog must name its catalog, with "no fallback to catalogs advertised in capabilities". We would tag to follow the spec.

## What we built from it
- The page's ask catalog is now the slim one (our four components only), registered next to the basic catalog. It was a copy of the basic catalog plus ours.
- Surfaces built by our own tools (chart, table, stat, dropdown form) now use the basic catalog as the surface default, with each of our components tagged. Before, they used the ask catalog as the default and put basic components such as `Card` in it.
- The agent holds the slim catalog as a file and loads it with `Catalog.from_json`. The page's export is the source: a page test fails when the file drifts, and a command rewrites it. The agent's tests apply every widget message to the SDK's renderer state with both catalogs, so a wrong value in one of our components is rejected.
- The page now sends its catalog ids with every turn, and the agent narrows its prompt and tools to them (next section). The fallbacks (buttons, dropdown, chips, text box), the "Other" box and the configuration file from the plan in [Asking with Choices: Who Decides the Widget](asking-with-choices-and-capabilities.md) are built too. Inline catalogs stay available for prototyping and for a page that offers components the agent has never seen.

## The agent adapts every turn
A middleware reads the catalog names the page sent this turn and picks one of three levels. Nothing sent, or both catalogs: everything, as before. Basic only: the chart, table and stats tools are hidden, a dropdown becomes a text box, and the prompt says the page cannot draw those, so data is written as plain text. No basic catalog (an unknown id, an empty list, or our catalog alone): the form tool is hidden too and the model answers in words. Our catalog alone counts as none because our widgets sit inside the basic Card, Row and Column.

Checked with the real model on a bar-chart request: both catalogs gave a chart, basic only gave a markdown table, and an unknown catalog gave plain text with the question asked in words. The prompt was cut into pieces that join back into the exact old text, and the middleware swaps that text inside the system message, so the instructions Deep Agents adds around it survive.

Later change: the A2UI writing guide that used to close this prompt is now sent only when the config asks for it, because it was most of the prompt and every model call re-read it. Forms, charts, tables and number cards are drawn by code, so the model does not need the guide; it matters only if the model writes its own free-form UI. See [ask-agent Cost](ask-agent-cost-and-prompt-caching.md).

Two things we learned:
- **Test runs were sending traces.** The repo's env file turns tracing on when the agent package is imported, so scripted test runs had been creating real traces. Once the new middleware step was traced, LangSmith serialized the scripted test model, which read its reply list to the end; the model's next call then failed (45 tests failed in that first run). A test setup file now turns tracing off before anything is imported.
- **Use the real id.** A guessed basic catalog id was read as an unknown catalog, so a test that meant "basic only" silently tested "none". The basic catalog's id ends in `catalog.json`.

## Browser check
A page that lists only the basic catalog, and one that lists only an unknown catalog, were also run in the real page (the test rewrote the capabilities the page sends): no chart or widget from us was drawn, the model wrote a text bar chart or asked in words, and the form drew as buttons on the basic-only page.

Mixed surfaces render in the real React renderer. A headless Chrome run against a scripted agent drew the table, the number cards, the dropdown form (including its lock after an answer) and the chart, with no console errors.

## Not verified
- Whether the page library will add `allowedCallers` to its export. We saw it missing in the version we installed.
- How well the model chooses between a custom component and a basic one when both could fit. The set of scenarios now runs against the real model (see [the offline eval scenarios](ask-ui-offline-eval-scenarios.md)): most pass 3 of 3, and the misses are about whether the model asks first or asks for everything in one form.

## See Also
- [Asking with Choices: Who Decides the Widget](asking-with-choices-and-capabilities.md)
- [Building Your Own A2UI Widgets](own-a2ui-widgets.md)
- [Evaluating CopilotKit's Generative UI](copilotkit-generative-ui-evaluation.md)
- [A2UI Versions and Renderers: What Runs Where](a2ui-versions-and-renderers.md)
