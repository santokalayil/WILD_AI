# Streaming an Agent Turn

> Sources: LangChain documentation, LangGraph streaming page and Deep Agents repository, 2026-12-29; A2A project, protocol specification, 2026-12-29; A2UI project, agent integration guide, 2026-12-29; our own build and measurements, 2026-12-29
> Raw: [Streaming documentation notes](../../raw/agent-building/2026-12-29-streaming-docs-langgraph-a2a-a2ui.md)
> Updated: 2026-12-29

## Overview

Status: built and committed in ask-agent and ask-ui (2026-12-29). Our chat did not stream before. The agent waited for the whole turn to finish, then sent everything at once. The pieces after it (the SSE route, the relay, the page) already pass events as they come, so the fix sits in the agent's `run_turn`. The documentation of LangGraph, Deep Agents, A2A and A2UI all point the same way: stream tokens and tool progress while the turn runs, and send each widget as soon as it is ready.

## What the documentation says

- **LangGraph:** the documented format is `stream_mode=["messages","updates","custom"]` with `version="v2"`, which needs LangGraph 1.1 or later (we run 1.3.6). `messages` carries the model's tokens, `updates` fires when a node finishes (so a tool result is ready), and `custom` carries progress that a tool sends with `get_stream_writer()`.
- **Deep Agents:** same modes. Its own tests stream with `subgraphs=True`, and tool-call arguments arrive in pieces that must be added together.
- **A2A:** streaming uses status updates and artifact chunks. A chunk has an id plus `append` and `lastChunk`. Version 1.0 wraps events as `statusUpdate` and `artifactUpdate` and drops the `final` flag. We do not speak A2A, but our events can follow the same shape (an id, an append meaning, a last-chunk marker), so a later A2A wrapper is a simple mapping.
- **A2UI:** the integration guide feeds each model chunk into the processor stream and sends messages as soon as they are ready. The stream only emits early if the model writes the root component first.

## What was built

1. **Agent.** `run_turn` reads the graph's v2 stream (`messages` and `updates`, with `subgraphs=True`) in a small reader class (`stream.py`). It sends `text_delta` events (with a message id), a `status` line when a tool call starts, and each widget when its tool finishes.
2. **Widget order.** Tools run side by side and finish in any order, so a widget waits until every call before it has finished. The page gets widgets in the order the model asked for them.
3. **Relay and page.** ask-ui passes the new events through. The page appends pieces to the bubble with the same id and shows a status line above the message box while a tool runs.
4. **Retry.** See below. Cost reporting is unchanged: the usage line still shows calls, tokens, cache share and cost.

## Results (single runs, 2026-12-29)

- **Real turn through the agent server:** a status line at 2624 ms ("Using agent_name…"), the first words at 3642 ms, done at 3916 ms. 23 word pieces in all.
- **Bursts:** 18 of the 23 pieces arrived within 3 ms of each other (3642 to 3645 ms). The other 5 came between 3656 and 3735 ms. So the Azure deployment, through LiteLLM and the Responses bridge, hands over words in bursts, not one at a time. Streaming mainly helps long answers and the status line, not short replies.
- **In a real browser** the bubble grew in steps: 9, 73, 107, then 126 characters, about 40 ms apart. A chart request showed "Reading the sales figures…" at 1677 ms and "Drawing a chart…" at 3341 ms, then the chart.
- **Cost still visible:** the server log still prints one usage line per turn (2 model calls, input 7774 tokens, 50 percent cached, cost $0.000551 for that turn).
- **Not measured:** an average over many turns, and the retry path with a real model (model-written A2UI is off by default, so retry was tested with a scripted model only).

## Catches worth remembering

- The library's fake chat model drops tool calls when it streams. The tests use a small fake that sends words, then tool calls.
- A streamed chunk's `type` is "AIMessageChunk", not "ai". Check with `isinstance(message, AIMessage)`.
- LangGraph also puts finished tool messages into the `messages` stream. Skip them.
- A short line the model writes before a tool call now shows as its own bubble. Before, only the final reply was shown.
- An older ask-ui in front of a newer agent drops the new events and shows nothing, so restart both together.

## Decision: subagent tokens stay in for now

Deep Agents has a built-in subagent. With `subgraphs=True`, its tokens would show in the chat too. We decided that is fine at this stage and we will not filter them. If it gets noisy, the main agent's tokens can be told apart by an empty namespace (`ns`) or by the `lc_agent_name` metadata.

## The retry problem and its fix (built)

Our retry loop checks the finished reply and, if the form is wrong, asks the model again. With streaming, words are already on screen, so a retry cannot take them back. The fix has two parts:

- **Forms and charts built by tools:** the check is inside the tool. A bad form comes back to the model as a tool error, the model fixes it in the same turn, and the user never sees the failed try. This was already true; a test now covers a form tool call that cannot work.
- **A2UI the model writes as text** (off by default): only the A2UI block is held until it is complete and valid, while plain text streams freely. A bad block is retried alone. The retry message says the user already read the words and asks for only the corrected form, and the retry's words are never shown. Because the block is held, nothing half-drawn ever reaches the page, so A2UI's repair path (`update=true`, or `deleteSurface`) is not needed here.

## See Also

- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Asking the User With Forms](asking-the-user-with-forms.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [LangSmith IDs and Metadata](langsmith-ids-and-metadata.md)
