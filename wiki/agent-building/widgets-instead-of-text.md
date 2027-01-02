# Widgets Instead of Text: Why the Model Typed Tables and Drew ASCII

> Sources: this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md) projects; local probes and real-model browser runs, 2027-01-02
> Raw: [Widgets over text: probes and real-model runs](../../raw/agent-building/2027-01-02-widgets-over-text-probes.md)
> Updated: 2027-01-02

## Overview
Three odd answers had one family of causes. A markdown table showed as a line of pipe characters. The model typed a table of percentages it had worked out. It drew a story's graph as ASCII art in a code block although the chart widget was there. Two causes were ours: the page's markdown library had no tables, and our "never invent numbers" wording made made-up values look forbidden, so the model fell back to text. The fixes are one plugin, careful wording, and one general rule: use the widget that fits and do not imitate it in text.

## A table that showed as pipes
The page draws markdown with react-markdown, which follows plain markdown. Tables are a GFM extension, so without the `remark-gfm` plugin a table is one paragraph: the browser shows the line breaks inside a paragraph as spaces, so it looks like one line. A probe on a well-formed table confirmed it. Adding `remark-gfm` (version 4.0.1, MIT) draws tables and also strikethrough and task lists. Tests keep raw HTML, images and `javascript:` links blocked, inside tables too. `npm audit` reports the same 3 high severity findings before and after: zod, pulled in by the A2UI packages.

## "Never invent numbers" caused two of them
The chart and table tools said to use only what a tool returned, and the prompt said "Never invent numbers". That is right for business figures and wrong at two edges:
- **Worked-out rows.** The model had calculated percentages from a tool's numbers. They were not "what a tool returned", so it typed a markdown table. The wording now allows rows worked out from what a tool returned (percentages, totals) and still forbids invented rows.
- **Made-up values for a story.** A chart of story values seemed forbidden, so the model's reasoning summary settled on "a conceptual graph, possibly in ASCII form". The wording now lets an illustrative chart use made-up values if its title says they are example data. Real data must still come from a tool and is never invented.

## The general rule
One sentence in the prompt now covers every widget: "When a widget tool fits what you want to show or ask, call it instead of imitating it in text, such as ASCII art, markdown tables, lists of headline numbers or hand-written forms."

The list is built for each page from the widgets it can draw. A page that cannot draw charts is not told to avoid ASCII, so the rule never contradicts the text fallback that page still gets, and a page that draws nothing gets no such sentence. Number cards got the same wording change as charts and tables.

## What we checked
All of it against the real model in headless Chrome, a few runs each:
- The table conversation (a line chart, then normalised growth against January), 5 runs: 4 drew a table widget. The fifth had no table of any kind, and what it wrote was not captured.
- The story with graphs, 3 runs: each one chart widget with an example-data title (one in looser words) and no ASCII block.
- A story with a table and key numbers, 2 runs: table widget and number cards, no markdown table.
- The guard, a chart of a customer that does not exist, 2 runs each time: the agent looked the customer up, drew nothing and asked the user. A real customer got `get_sales` then `show_chart` with a plain title.
- Tests: ask-agent 554 passed, the page 352 passed.

## Limits
- The model is not deterministic and each check ran only a few times, so an occasional miss is possible.
- The example label is a request in the wording, not something code enforces; one title put it in looser words.

## Small things from the new page look
A patch in a GitHub issue brought a new chat look with five themes. Flat is the default, held in one constant (`DEFAULT_THEME`). The starter questions became a page setting (`starters`), with `?starters=A|B` for one visit and `?starters=off` to hide them. A module called `chats.ts` next to `Chats.tsx` would clash on a case-insensitive file system such as macOS, so the chat-list rules live in `chatList.ts`.

## See Also
- [Building Your Own A2UI Widgets: Charts, Tables, Stat Cards and a Dropdown](own-a2ui-widgets.md)
- [Asking with Choices: Who Decides the Widget](asking-with-choices-and-capabilities.md)
- [Tool Calls in the Chat](tool-calls-in-the-chat.md)
