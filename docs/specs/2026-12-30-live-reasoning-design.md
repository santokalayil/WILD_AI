# Live reasoning in the chat page: design

Status: approved by the owner in conversation ("perfect. please do"), 2026-12-30.

## Why

The page shows "Thinking…" while the model works, but that is a fixed label, not what the model is thinking. The
model does reason (its replies report reasoning tokens), and the user wants to watch it live, like other agent UIs.

## What we found (checked against the real deployment)

- Today the agent calls Azure Chat Completions. On that route no reasoning text comes back, only a token count.
- On the Responses route (`azure/responses/<deployment>` in LiteLLM) the model returns a reasoning *summary*, but
  only when asked with `reasoning_effort={"effort": ..., "summary": "detailed"}`. A plain effort string returns none.
- `ChatLiteLLM` keeps it: streamed, the text arrives in `additional_kwargs["reasoning_content"]` of each chunk.
- AG-UI has events for it: `REASONING_START`, `REASONING_MESSAGE_START`, `REASONING_MESSAGE_CONTENT`,
  `REASONING_MESSAGE_END`, `REASONING_END`. The page library has a hook for each.
- What the model returns is a summary the provider writes, not the raw chain of thought. The UI must not call it that.

## Goal

When a bundle asks for it, the reasoning summary streams to the page while the model works, and the page shows it
live. When a bundle does not ask for it, nothing changes.

## Non-goals

- The raw chain of thought (no provider returns it).
- Saving reasoning in the transcript or in history. It is shown during the run and then goes away, like the steps.
- Reasoning from the Anthropic route or other providers. Only what LiteLLM puts in `reasoning_content`.

## Approaches

1. **Request the summary in the bundle, forward it as its own event (picked).** The profile gets a `[reasoning]`
   table; the model is built with it; the stream reader turns `reasoning_content` into a new port event; the AG-UI
   adapter turns that into `REASONING_*`; the page shows it. Each layer does one thing, and a bundle that leaves the
   table out is unchanged.
2. Put reasoning in the chat text. Rejected: it mixes the model's notes with the answer, and the transcript would
   keep it.
3. Fake it with more status lines. Rejected: it is the "looking intelligent" the owner does not want.

## Design

**Profile (`profile.toml`)**: an optional table. Leaving it out keeps today's behaviour exactly.

```toml
[reasoning]
effort = "medium"      # low | medium | high
summary = "detailed"   # auto | concise | detailed | off   (off = do not ask for reasoning text)
```

The bundle's `model` must name a Responses-route model (`azure/responses/gpt-6-luna`). If `[reasoning]` is set on a
model that does not return summaries, the page simply shows nothing extra; no error.

**Model (`llm.py`)**: `build_model(name, reasoning=None)`. With a reasoning table whose summary is not `off`, it passes
`model_kwargs={"reasoning_effort": {"effort": ..., "summary": ...}}`. Sub-agents that name their own `model` get the
plain model, as today.

**Port (`port.py`)**: `ReasoningDelta(id, text)`, a piece of the model's reasoning summary; pieces with the same `id`
belong to one block. Added to the `Event` union, so `ag_ui.run_events` (which ends in `assert_never`) and
`tests/test_events_handled.py` must handle it.

**Stream (`stream.py`)**: `TurnStream._words` also reads `additional_kwargs["reasoning_content"]` of a message or chunk
and returns a `ReasoningDelta(message id, text)` for it. It is not held back, not part of the answer text, and not
checked as A2UI.

**AG-UI (`ag_ui.py`)**: the first `ReasoningDelta` of an id opens `REASONING_START` + `REASONING_MESSAGE_START`
(role `reasoning`); each piece is a `REASONING_MESSAGE_CONTENT`; the block is closed with `REASONING_MESSAGE_END` +
`REASONING_END` when another kind of event arrives, a different reasoning id starts, or the run ends (also on error).

**Relay (ask-ui)**: translates nothing, so it needs no change. A test pins that.

**Page (ask-ui frontend)**:
- `SessionHandlers.onReasoningDelta(id, text)`, called from the new subscriber hooks in `agui.ts`.
- A small pane near the status steps shows the reasoning text as it grows: muted, a few lines tall, labelled
  "Reasoning summary". Changed after the measurements below: the summary arrives about half a second before the
  answer, so clearing it when the answer starts would hide it almost at once. It is open while the run lasts, closed
  when the run ends, and stays one click away until the next question starts. A block that runs long keeps its
  newest 1500 characters and the pane scrolls.
- Plain React state, same lifecycle as `steps`; the rules (append, clear) live in a no-React module so they test alone.
- Page switch: `?reasoning=off` hides the pane for one visit (same pattern as `?stagger=off`); default on.
  A bundle that does not request a summary never sends any, so the pane never appears for it.

## Risks, to be checked with the real model before we call it done

1. Tool calls on the Responses route inside the Deep Agent (arguments may stream differently from Chat Completions;
   the status-line logic depends on that).
2. Sub-agents run on the same model and their reasoning also streams (`subgraphs=True`). It is shown like their text.
3. Cost and latency: a detailed summary costs reasoning tokens that are already spent, but the route is different.
   Measure one turn before and after.
4. The `reasoning_items` the wrapper keeps (encrypted) are for replaying reasoning to the model. Ignore them here.

## Measured with the real model (after the agent side was built)

- Tool calls work on the Responses route inside the Deep Agent. The status lines come out the same as on Chat
  Completions ("Reading the sales figures: Sajan…", then "Drawing a chart: …").
- A simple tool turn returned no reasoning text at all. A question that needs working out returned 436 and 489
  characters in 79 and 104 small pieces.
- The summary does not stream during the wait. It arrives as a burst of about 0.5 s, at the end of the model's
  step (first piece at 4.4 s and 7.2 s in the two runs, last 0.5 to 0.7 s later), just before the answer starts.
  So the page shows the model's own words about its reasoning, but the "Thinking…" wait is not filled by them.

## Follow-up: inline by default

The bottom pane turned out to be a weak place for it, because the summary arrives only half a second before the
answer and the pane reset on every question. The page now keeps the steps and the summary in one block per run,
inside the chat above that run's answer, folded when the run ends and kept after it. `?progress=inline|bottom|off`
chooses (default inline); `bottom` is the pane described above. Page only; nothing in the agent changed.

## Left to the builder

Names of the CSS classes, the exact height of the pane, and the test fixtures.
