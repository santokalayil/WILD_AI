# LangSmith Ids and Metadata

> Sources: LangSmith documentation (threads, distributed tracing), collected 2026-12-25; LangGraph checkpoint source, version 4.4.2; this repo's [labels.py](../../projects/ask-wiki/ask_wiki/labels.py) and [san_agent.py](../../projects/ask-agent/ask_agent/san_agent.py)
> Raw: [LangSmith: Configure threads](../../raw/agent-building/langsmith-configure-threads.md); [LangSmith: distributed tracing](../../raw/agent-building/langsmith-distributed-tracing.md); [LangGraph source: checkpoint metadata](../../raw/agent-building/langgraph-source-checkpoint-metadata.md)
> Updated: 2026-12-25

## Overview
An agent run touches several ids that look alike. This article says what each is for, where it goes in a LangChain config (`metadata` versus `configurable`), and what we pass for every turn.

## The ids
| Id | What it is | Where it goes |
|---|---|---|
| `run_id` | One run. Make a new one for every call | the config's `run_id` |
| `thread_id` (or `session_id`) | Groups several turns of one conversation into a LangSmith thread | LangSmith reads it from `metadata`; the checkpointer reads `thread_id` from `configurable` |
| `user_id` | The end user of the trace | `metadata` |
| `a2a_task_id` | Our label for an A2A task, when one exists | `metadata` |

- LangSmith groups a thread by a metadata key that is `session_id` or `thread_id`. It recommends UUID v7 values, and its SDK has a `uuid7` helper.
- A separate `user_id` metadata key records the end user of each trace.
- If the same `run_id` is sent twice, only the first run is recorded, so we make a fresh one per turn ([san_agent.py](../../projects/ask-agent/ask_agent/san_agent.py) comment).
- Distributed tracing links runs across services with a `langsmith-trace` header and an optional `baggage` header for metadata and tags. The docs say to accept these only from trusted services.

## Metadata versus configurable
- `configurable` is how a run is configured, and the checkpointer finds its state with `thread_id` there. `metadata` is labelling, and LangSmith groups by the metadata key. So the thread id appears in both, on purpose.
- Checkpoints also copy values from the config's metadata and configurable into their own stored metadata. Only strings, numbers and booleans are copied. Keys starting with `__` are skipped, and so are these nine: `thread_id`, `checkpoint_id`, `checkpoint_ns`, `checkpoint_map`, `langgraph_step`, `langgraph_node`, `langgraph_triggers`, `langgraph_path` and `langgraph_checkpoint_ns`. Everything else you put there is saved with each checkpoint, so keep it free of secrets.

## What we send
Every turn in [ask-agent](../../projects/ask-agent/ask_agent/san_agent.py) sends a run name, `metadata` with `user_id` and `thread_id`, the same `thread_id` in `configurable`, a recursion limit and a new `uuid7` run id. A turn that resumes a paused form is a separate run with its own id, and it shares the thread id, so both show in one thread. The labels for [ask-wiki](../../projects/ask-wiki/ask_wiki/labels.py) are built in one place so a typo in the key cannot stop the grouping.

Labels go to LangSmith with the trace. Put no secrets, names or account numbers in them, and use an opaque id for the user.

## See Also
- [Run, Trace, Turn, Thread, Task: One Vocabulary](run-trace-turn-thread-vocabulary.md)
- [Deep Agents Middleware Notes](deep-agents-middleware-notes.md)
- [The ask-* Stack](ask-stack-decisions.md)
