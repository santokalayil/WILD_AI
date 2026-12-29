# OpenUI Against A2UI

> Sources: Thesys, OpenUI README, documentation, comparison page, benchmark method and data, and the State of Generative UI 2026 report, 2026-12-29 (all written by the maker of OpenUI); this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md); our own build, 2026-12-29
> Raw: [OpenUI and its benchmark against A2UI: documentation and data excerpts](../../raw/agent-building/2026-12-29-openui-sources.md)
> Updated: 2026-12-29

## Overview

OpenUI is a generative UI framework from Thesys. Like A2UI, it is something the model writes for the page to draw, so on the [protocol map](agent-protocol-map.md) it sits in the same place as A2UI and not with the links (AG-UI, A2A, MCP). It would replace only our UI layer. Thesys publishes a benchmark in which OpenUI writes about half as many tokens per screen as A2UI and costs about half as much per screen. The benchmark is run by the maker of OpenUI, so read the numbers as an upper bound.

Status: not decided and not tried. Nothing here has been run by us.

## What OpenUI is

- "OpenUI is a full-stack, framework-agnostic Generative UI framework built around a compact, streaming-first language." The language is OpenUI Lang, a short line-based text format that the model writes one component per line.
- You define a component library, OpenUI generates the system prompt from it, and a renderer draws each line as it arrives.
- Renderers: React and React Native (one package, `@openuidev/react-lang`), Svelte, Vue, Angular, SwiftUI and Jetpack Compose. A channels package renders the same output in Slack, Teams, Discord, Telegram and WhatsApp. A Python server package exists.
- The docs claim a lot of reach: "Every web and native renderer follows @openuidev/react-lang 1.3, so every 1.0 language feature works on every web and native platform." That is the maker's claim and we did not check it.
- React Native is documented as "a React Native build with the same API", but it was fixed only recently. Release 1.0.2 (2026-10-27) says the React Native entry "now renders React Native primitives instead of DOM elements", and a GitHub issue (523) reports an Android Expo Go crash from the web elements before that.
- It ships a chat UI, called Agent Interface: "A React SDK for a complete chat interface, with threads, streaming messages, tool activity, and generated components." It can also fetch data on the page. A2UI has neither, according to the OpenUI comparison table.
- It is MIT licensed. Thesys also sells an optional cloud (a gateway, autofix and a reliability dashboard).
- Its docs name many integrations, including LangGraph, Google ADK and AG-UI, so it can ride the same transports as A2UI.

## What it would replace in our stack

Only the UI layer, in three places: the format the model writes (A2UI text becomes OpenUI Lang), the component list (our slim catalog becomes an OpenUI library plus a generated prompt) and the renderer on the page. The agent, the tools, the stream and the relay stay as they are.

Also to redo, in our reading: how the page tells the agent which widgets it can draw, how a form resumes from a click, the tests, and the wiki articles about A2UI.

## Their benchmark

Thesys ran six models on 46 briefs, four generations each, which is 1,104 runs per format. Every format used its own SDK prompt generator and parser, and the same 70 components and the same two worked examples. The data was updated 2026-08-18.

| Format | Valid | Blank screens | System prompt tokens | Output tokens per screen |
| --- | --- | --- | --- | --- |
| OpenUI | 96.9% | 1 | 5031 | 1362 |
| A2UI | 95.6% | 37 | 12610 | 2823 |
| json-render | 82.8% | 4 | 7651 | 3258 |

Per model, valid share and the cost of 46 screens:

| Model | OpenUI valid | A2UI valid | OpenUI cost | A2UI cost |
| --- | --- | --- | --- | --- |
| GPT-5.6 Sol | 99.5% | 96.2% | $3.08 | $6.84 |
| Claude Opus 4.8 | 98.9% | 99.5% | $2.27 | $5.85 |
| Kimi K3 | 96.2% | 95.7% | $1.53 | $3.16 |
| Qwen3.8 2.4T | 91.8% | 91.3% | $0.81 | $1.90 |
| Muse Spark 1.2 | 96.2% | 96.7% | $0.71 | $1.38 |
| Gemini 3.7 Flash | 98.9% | 94.0% | $0.42 | $0.95 |

Computed from the tables above:
- Output per screen: 2823 divided by 1362 is 2.07, so A2UI wrote about twice as many tokens. System prompt: 12610 divided by 5031 is 2.51.
- Cost: A2UI divided by OpenUI is 2.22 for GPT-5.6 Sol (6.84 over 3.08), 2.58 for Claude Opus 4.8, 2.07 for Kimi K3, 2.35 for Qwen3.8 2.4T, 1.94 for Muse Spark 1.2 and 2.26 for Gemini 3.7 Flash. So OpenUI cost 1.9 to 2.6 times less on every model.
- Validity: the gap is 1.3 points (96.9% minus 95.6%). A2UI was ahead on two of the six models, Claude Opus 4.8 and Muse Spark 1.2.

## Caveats

- **Maker-run.** Thesys wrote the benchmark and scored every run with its own parser: "Every row is scored by one build of the shipped OpenUI parser, lang-core 0.2.16". The 70 components come from its own library. The raw outputs are published, so others can score them again.
- **The "3x" claim is not what was measured.** The comparison table rates A2UI at 3x the tokens, but the 7-scenario token benchmark covers only YAML, Vercel JSON-Render and Thesys C1 JSON, with no A2UI sample. The direct A2UI measurement gives about twice the output tokens (2823 over 1362).
- **The validity gap moves.** A draft of their post had "OpenUI 92.9 / A2UI 92.4 / json-render 81.3". The final run has 96.9% and 95.6%.
- **Which A2UI.** The report describes A2UI as "v0.9.1 as of June 2026, with v1.0 at release-candidate stage". The benchmark data does not say which version or format was tested. We use v1.0 in its compact text form, so our gap is probably smaller (not measured).
- **Our prompt.** The slim catalog already cuts our prompt, and a cached prompt costs less, so the 12610 against 5031 gap should matter less for us. The output gap is the one that stays.

## What each side offers

OpenUI, per its docs: renderers for React and React Native, Svelte, Vue, Angular, SwiftUI and Jetpack Compose, a React chat UI, data fetching on the page, and chat platforms. Its React Native build is documented but only drew native views from release 1.0.2 (2026-10-27) on, and we did not try it. For A2UI, React Native had no official renderer and the one community renderer targeted an older protocol version when we looked (see [A2UI Versions and Renderers](a2ui-versions-and-renderers.md)). How well OpenUI's React Native build works today was not checked.

A2UI, per the OpenUI report itself: "an explicit catalog-negotiation handshake" and renderers beyond the web such as Flutter. It is an open protocol, while OpenUI is one vendor's framework with an optional paid cloud. The report's own advice is "OpenUI where per-response cost and TTFR dominate; A2UI where Flutter or native widgets are required".

## Who builds it

Thesys builds OpenUI. We looked for a link to the opencode project and found none in these sources.

## What we have not checked

We did not run OpenUI, re-score the benchmark, or read the A2UI version it used. We did not check whether OpenUI can pause for a form and resume from a click as our `ask_user` does, or send the page's widget list to the agent, or how mature its React Native build is beyond what its release notes and issues say.

## Reading (mine, not from the sources)

The real question is our own tokens per screen, not theirs. A small spike would answer it: write our chart, table and form widgets in OpenUI, run them on our own model, and compare output tokens per screen with our A2UI text form. If the gap is near 2x, the cost case is real. If it is near zero, the case rests on reach (React Native and mobile) instead of cost.

## How we explain it in the page

The OpenUI against A2UI section of the How it works tab has two views drawn with OpenPencil: what it would replace, and the benchmark with a bar for each format on each row. On the second view a button sits over each row and explains it. Tests read the checked-in drawings, so the page and the drawings cannot drift apart. The drawing code is in [ask-diagrams](../../projects/ask-diagrams/README.md) and the page code in [ask-ui](../../projects/ask-ui/README.md).

## See Also

- [Where AG-UI, A2UI, A2A and MCP Sit](agent-protocol-map.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
