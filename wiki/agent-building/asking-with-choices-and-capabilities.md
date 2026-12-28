# Asking with Choices: Who Decides the Widget

> Sources: Claude Agent SDK documentation on clarifying questions, collected 2026-12-28; A2UI v1.0 basic catalog guide, collected 2026-12-28; A2UI v1.0 protocol specification, collected 2026-12-25; the installed A2UI page library and Python SDK, read 2026-12-28
> Raw: [Claude Agent SDK clarifying questions (excerpt)](../../raw/agent-building/claude-agent-sdk-ask-user-question.md); [A2UI basic catalog guide (excerpt)](../../raw/agent-building/a2ui-basic-catalog-guide-excerpt.md); [A2UI protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md); [A2UI SDK source (inline catalogs)](../../raw/agent-building/a2ui-sdk-inline-catalog-source.md); [Slim catalog spike: our own run output](../../raw/agent-building/slim-catalog-spike-results.md)
> Updated: 2026-12-28

## Overview
When an agent asks the user to pick one value (a customer, a format), two questions come up: who decides how the pick is drawn, the model or the code, and how the agent learns what the page can draw. This article records what Claude's own question tool and the A2UI spec do, what we chose, and how the choice is now built.

## How Claude's own question tool does it
The model writes the questions. Each has a question text, a short header, a list of options and a flag for picking several. Your app decides how to display them and returns the chosen label as the answer. The documented limits are 1-4 questions per call with 2-4 options each, and the docs say Claude generates the questions and options. Because the predefined options will not always cover what users want, the docs tell the app to add an extra "Other" choice that accepts typed text, and to use that text as the answer value.

## What A2UI offers for a pick
The basic catalog's `ChoicePicker` has two display styles. The default is a list of checkboxes (several choices) or radio buttons (one choice). The other is a horizontal, wrapping row of selectable chips. A `filterable` flag adds a search box. It binds to an array of strings, so even a single pick is a list, and a tap only toggles the selection, so a separate submit is still needed. There is no dropdown, which is why ask-ui has its own `Select` ([Building Your Own A2UI Widgets](own-a2ui-widgets.md)). The spec gives no rule for choosing a widget by the number of options.

## What we decided
- **The model says what to ask, code decides how to draw it.** The model passes the field and, when it knows every valid value (for example from a lookup tool), the options. Code picks the widget from the data it receives: a few short options as buttons in a row, more as a dropdown, no options as a text box. Reasons: it is predictable, testable and free, and a model that writes widgets itself can get the wiring wrong (see [Asking the User with Forms](asking-the-user-with-forms.md)).
- **Thresholds live in configuration, not in code.** The number of options that still counts as "few", and the longest label that fits on a button, are named settings in one file.
- **Every choice gets an "Other" box**, as in Claude's tool, so a wrong or incomplete option list never traps the user.
- **An optional style hint from the model** is accepted but checked by code, with the automatic rule as the default (built).

## What is built
The model gives a field and, when it knows them, the valid options. Code picks the widget, in this order: no options is a text box; buttons when the form has one field, at most 3 options and every label at most 24 characters (each button sends its own value, so there is no submit button); then a dropdown if the page can draw one; then chips (the basic `ChoicePicker` in its chips style); then a text box. A widget is used only if the page can draw it and `widgets.toml` allows it; the file also holds the two button thresholds, `allow_other` and an `allow` list that can switch widgets off. The same set hides the chart, table and stats tools and shapes the system prompt.

A one-field choice also gets an "other" box with its own "Use this answer" button. With it on, a typed answer is not checked against the options (a wrong list never traps the user); with `allow_other` off the answer must be an option. Two fields share one submit button, so there are no buttons and no other box in a form with two fields.

Checked in a real browser with the real model: buttons, an answer typed in the other box, chips and a dropdown all drew and answered, with no console errors. The model took a typed name that was not a customer and showed a second form asking for a valid one. One cosmetic lesson: a required check on the other box or on the chips picker shows a red message before the user has touched anything, so those two have no check and their buttons stay disabled instead. The model can also add an optional style hint to a field (buttons, chips or dropdown). Code treats it as a suggestion: it is used only if the page can draw it, the config allows it and it fits. It is off by default (`allow_style_hint`): with the hint available, only 3 of 8 sessions got buttons for two short options because the model often chose a dropdown, and a stricter description only moved that to 5 of 8; with the hint ignored it was 8 of 8.

## Do not assume the page's catalog
Our agent currently writes catalog ids into every message (the basic one as the surface default, ours on each of our components). That is an assumption, and the spec has a better way. The renderer sends its capabilities with each turn: `supportedCatalogIds` (required, ordered by renderer preference) and optionally `inlineCatalogs`, full catalog definitions the renderer provides itself. Capabilities carried per message are scoped to that turn, and omitting them withdraws A2UI for that turn. The agent declares whether it accepts inline catalogs.

Both libraries we use already support this. The page library has `getRendererCapabilities` with an `includeInlineCatalogs` option. The Python SDK's generator takes `accepts_inline_catalogs=True`, and inline catalogs sent in the renderer capabilities then become active, so the prompt describes whatever the page offers. The plan, in order: check that the page can export its own custom components this way, send capabilities with each turn, build the prompt and the widget choice from them with fallbacks (buttons or dropdown, then chips, then a text box; a table, then plain text), then add a configuration file that restricts what is allowed (`all` for no limit).

The spike has since run: the page's export works for our custom components, but sent inline each turn it was rejected by the SDK, doubled the prompt and was large. The documented fix is a slim custom catalog held by the agent as a file, with the page advertising ids only. That is built, including the agent narrowing its tools and prompt per turn. See [A2UI Custom Catalogs in Practice](a2ui-slim-catalogs-and-capabilities.md).

## See Also
- [A2UI Custom Catalogs in Practice: Slim Catalogs, Capabilities and Three Caveats](a2ui-slim-catalogs-and-capabilities.md)
- [Building Your Own A2UI Widgets](own-a2ui-widgets.md)
- [Asking the User with Forms](asking-the-user-with-forms.md)
- [Evaluating CopilotKit's Generative UI](copilotkit-generative-ui-evaluation.md)
- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
