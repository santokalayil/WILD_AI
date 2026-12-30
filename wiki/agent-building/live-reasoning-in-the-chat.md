# Showing the Model's Reasoning in the Chat

> Sources: Local probes against the demo deployment and the ask-ui page, 2026-12-30; AG-UI event types from the `ag_ui` package, 2026-12-30; the repo's design doc [live reasoning design](../../docs/specs/2026-12-30-live-reasoning-design.md), 2026-12-30
> Raw: [Live reasoning probes](../../raw/agent-building/2026-12-30-live-reasoning-probes.md)
> Updated: 2026-12-30

## Overview

Status: built and committed in ask-agent and ask-ui (2026-12-30), including the per-turn block in the chat. The chat used to show a fixed "Thinking…" label while the model worked. The model does reason, but the agent called Chat Completions, which counts reasoning tokens and returns no reasoning text. The fix is a different route (the Responses API) plus one specific request form. What comes back is a summary the provider writes, not the raw chain of thought, and it arrives as a short burst just before the answer, not during the wait.

## What we found

- **The old route returns no text.** Both a sync invoke and an async stream went to the Chat Completions path. The replies reported reasoning tokens (48 and 15 in one test) and nothing else.
- **The Responses route can return a summary, but only if asked the right way.** With LiteLLM the model name is `azure/responses/<deployment>`. A plain `reasoning_effort="medium"` gave an answer and no `reasoning_content`. The dict form `{"effort": "medium", "summary": "detailed"}` gave a readable summary, and streamed it (399 characters of reasoning against 81 of answer).
- **The LangChain wrapper keeps it.** Through `ChatLiteLLM`, passed as `model_kwargs={"reasoning_effort": {...}}`, the chunks carried `additional_kwargs["reasoning_content"]` (374 characters against 73 of answer). A different parameter name (`model_kwargs={"reasoning": {...}}`) returned nothing, which is the easy mistake.
- **Tool calls still work on the Responses route** inside the Deep Agent, with the same status lines as before.
- **It is not always there.** A plain chart request returned no reasoning text. The first model step of a tool turn (the one that only picks the tool) had none either. A question that needs working out gave 436 and 489 characters.

## When it arrives

The summary does not stream during the wait. In the two measured runs it came as 79 and 104 small pieces over about 0.5 s to 0.7 s, starting at 4.4 s and 7.2 s, right before the answer's first words. In the browser the pane appeared at 6028 ms and the answer 544 ms later. So the live reasoning does not fill the wait; "Thinking…" still does. This is how the provider produces the summary (after the reasoning ends), not something our code can change.

## What we built

- **Profile**: an optional `[reasoning]` table in a bundle's `profile.toml` (`effort`, `summary`; `summary = "off"` sets the effort and asks for no text). No table, no change.
- **Model**: `build_model(name, reasoning)` passes the dict form only when asked.
- **Port and stream**: a `ReasoningDelta` event; the stream reader copies `reasoning_content` into it, apart from the answer text, never read as A2UI.
- **AG-UI**: the route sends `REASONING_START`, `REASONING_MESSAGE_START` (role `reasoning`), one `REASONING_MESSAGE_CONTENT` per piece, `REASONING_MESSAGE_END`, `REASONING_END`. A block is closed as soon as anything else happens, so reasoning never interleaves with other events. The relay needed no change.
- **Page**: a "Reasoning summary" box, open while the agent works and closed after, with the text one click away until the next question. `?reasoning=off` hides it. It says "summary" because that is what it is.
- **Demo bundle**: now on `azure/responses/gpt-6-luna` with the table on.

## What LangSmith holds

Checked with LangChain's run collector in the same process (the LangSmith site itself was not seen): the model run that produced a summary has it in `reasoning_content` (381 characters in one run), next to `reasoning_items` (2635 bytes, encrypted, for replaying reasoning to the model) and the reasoning token count (44). A normal tool, an MCP tool and a local sub-agent each have their own runs with inputs and outputs; the sub-agent's runs nest under its `task` tool run. A remote A2A sub-agent shows only the `task` run, so what happens inside it is not traced from our side.

## Where it is shown: inline by default

Built (2026-12-30). The first version put the steps and the reasoning in one box above the message box, reset on each question. The summary arrives only half a second before the answer, so the box hid it almost at once and kept nothing. The page now keeps them per turn: one "work" block per run, put into the chat just above that run's answer or widget, open and live while the agent works, folded to one line (for example "Worked on this · 2 steps · reasoning summary") when the run ends, and kept for the rest of the visit. A question and its later answer are two runs, so two blocks. A block keeps every tool step of its turn; "Thinking…" and "Putting the answer together…" are not kept. The page setting `?progress=inline|bottom|off` (default inline) chooses it: `bottom` is the older single box, `off` shows nothing. `?reasoning=off` separately hides only the summary. It is a page change only; the agent and the AG-UI stream are unchanged. In a real browser run, two turns gave two folded blocks in place, one above an answer and one above a chart widget.

## Where a summary sits among the steps

Built (2026-12-30). The block first drew all its steps, then every reasoning summary under them. A summary that arrived after two steps was then pushed down by each step that came later, so the order on screen was not the order things happened. A summary now records how many steps were kept when it began, and the block draws it after that many steps; steps that come later go below it. A summary that began before any step is drawn above them all, and two that began together keep the order they began in. The model-step lines are not counted, because they are not kept. The tool-call list stays below the whole timeline.

Each summary also has its own fold, because one can run to a long paragraph. It is open while the run goes on, so it can be read live, and folded when the run ends. The label line (who thought it) stays and one click opens the words, so a finished block shows a short line per summary and not the paragraphs. Opening the whole block does not open the summaries inside it. In a real run the open state read open while the block was being written, folded after, and one click opened only the one clicked.

Tool calls follow the same rule: each records the steps kept when it arrived and is drawn there, among the steps and the summaries; a call and a summary that arrived together keep their arrival order. In a real run the summary appeared after its steps and never moved afterwards. That run did not hit the exact case that was reported (steps arriving after a summary); the unit tests cover it.

## See Also

- [Streaming an Agent Turn](streaming-agent-turns.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [LangSmith Ids and Metadata](langsmith-ids-and-metadata.md)
- [Who Says What: Telling Sub-Agent Runs Apart](who-says-what-sub-agent-runs.md): with sub-agents the block lists each reasoning block under who thought it; the bottom box still shows only the newest
