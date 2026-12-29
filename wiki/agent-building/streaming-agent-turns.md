# Streaming an Agent Turn

> Sources: LangChain documentation, LangGraph streaming page and Deep Agents repository, 2026-12-29; A2A project, protocol specification, 2026-12-29; A2UI project, agent integration guide, 2026-12-29; our own checks, 2026-12-29
> Raw: [Streaming documentation notes](../../raw/agent-building/2026-12-29-streaming-docs-langgraph-a2a-a2ui.md)
> Updated: 2026-12-29

## Overview

Our chat did not stream. The agent waited for the whole turn to finish, then sent everything at once. The pieces after it (the SSE route, the relay, the page) already pass events as they come, so the fix sits in the agent's `run_turn`. The documentation of LangGraph, Deep Agents, A2A and A2UI all point the same way: stream tokens and tool progress while the turn runs, and send each widget as soon as it is ready.

## What the documentation says

- **LangGraph:** the documented format is `stream_mode=["messages","updates","custom"]` with `version="v2"`, which needs LangGraph 1.1 or later (we run 1.3.6). `messages` carries the model's tokens, `updates` fires when a node finishes (so a tool result is ready), and `custom` carries progress that a tool sends with `get_stream_writer()`.
- **Deep Agents:** same modes. Its own tests stream with `subgraphs=True`, and tool-call arguments arrive in pieces that must be added together.
- **A2A:** streaming uses status updates and artifact chunks. A chunk has an id plus `append` and `lastChunk`. Version 1.0 wraps events as `statusUpdate` and `artifactUpdate` and drops the `final` flag. We do not speak A2A, but our events can follow the same shape (an id, an append meaning, a last-chunk marker), so a later A2A wrapper is a simple mapping.
- **A2UI:** the integration guide feeds each model chunk into the processor stream and sends messages as soon as they are ready. The stream only emits early if the model writes the root component first.

## The plan

1. **Spike.** One real call that measures time to first token and confirms the Azure deployment streams through LiteLLM. `ChatLiteLLM` has the streaming hooks, but this was not tested yet.
2. **Agent.** `run_turn` reads the stream and emits text deltas (with a message id), status lines and widgets. A widget goes out when its tool finishes, not at the end of the turn.
3. **Relay and page.** Pass the new events through. The page appends deltas to the current bubble and shows a status line while a tool runs.
4. **Retry.** See below.

## Decision: subagent tokens stay in for now

Deep Agents has a built-in subagent. With `subgraphs=True`, its tokens would show in the chat too. We decided that is fine at this stage and we will not filter them. If it gets noisy, the main agent's tokens can be told apart by an empty namespace (`ns`) or by the `lc_agent_name` metadata.

## The retry problem and its fix

Our retry loop checks the finished reply and, if the form is wrong, asks the model again. With streaming, words are already on screen, so a retry cannot take them back. The fix has two parts:

- **Forms and charts built by tools:** check inside the tool. A bad form comes back to the model as a tool error, the model fixes it in the same turn, and the user never sees the failed try.
- **A2UI the model writes as text** (off by default): hold only the A2UI block until it is complete and valid, while plain text streams freely. A bad block is retried alone, with a message that says to send the form without repeating the text. If a form had already started to draw, A2UI's own repair path covers it: `update=true`, or `deleteSurface`.

## See Also

- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Asking the User With Forms](asking-the-user-with-forms.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [LangSmith IDs and Metadata](langsmith-ids-and-metadata.md)
