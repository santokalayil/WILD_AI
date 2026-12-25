# Run, Trace, Turn, Thread, Task: One Vocabulary

> Sources: LangSmith documentation (observability concepts, threads, thread queries; an older revision of the threads guide), the A2A protocol's core concepts page, and the installed LangSmith Python package version 0.18.1, collected 2026-12-25
> Raw: [LangSmith observability concepts](../../raw/agent-building/langsmith-observability-concepts.md); [LangSmith: configure threads](../../raw/agent-building/langsmith-configure-threads.md); [LangSmith docs, older threads guide](../../raw/agent-building/langsmith-docs-threads-older-version.md); [LangSmith thread queries](../../raw/agent-building/langsmith-smithdb-thread-queries.md); [LangSmith SDK source](../../raw/agent-building/langsmith-source-agent-address-and-trace-id.md); [A2A core concepts](../../raw/agent-building/a2a-core-concepts.md)
> Updated: 2026-12-25

## Overview
LangSmith, LangGraph and A2A use overlapping words for different things. This article puts them side by side and records the edge cases that cost us time. For which id goes into `metadata` or `configurable`, and what a checkpoint keeps, see [LangSmith Ids and Metadata](langsmith-ids-and-metadata.md).

## Same word, different systems
| Word | LangSmith | A2A | In our apps |
|---|---|---|---|
| Turn | One exchange: the user's message and everything the agent does in reply. It is recorded as its own trace. | A single turn of communication, sent as one message by the client or the agent. | One `POST /turn` to ask-agent |
| Trace | The tree of runs for one turn | No such term on the concepts page | The root run's id is the trace id |
| Thread | A sequence of traces for one multi-turn session, grouped by a `thread_id` or `session_id` metadata key | No such term on the concepts page. A `contextId` groups tasks. | The browser's session id, sent as `thread_id` |
| Task | No such term | A stateful unit of work with an id and a lifecycle, so one task can take several turns | A label only (`a2a_task_id`), when A2A is in use |
| Context | No such term | A server-generated id that groups related tasks | Not used |
| User | The person served, recorded with `user_id` on the root run | The end user, human or automated | An opaque `user_id` |

## Edge cases worth knowing
- **The thread key must be on every run.** Runs without it, child runs included, drop out of thread filters, token counts and cost totals. Check child runs in a trace, not only the root.
- **Key names changed.** The current threads guide lists `session_id` and `thread_id`. An older revision of the guide also listed `conversation_id`. Use the first two.
- **Listing the turns of a thread** is a query for root runs filtered on the thread id, the way the thread-query migration page does it.
- **The trace id comes from the root run.** In the SDK source, a run with no parent takes its own id as its trace id. So the `run_id` you set on the root of a turn is also its trace id, and there is no separate id to set.
- **Half an agent address means no traces.** `LANGSMITH_AGENT_ID` needs `LANGSMITH_AGENT_ENVIRONMENT` as well. With only one set, the SDK warns when the client is created, then leaves calls that name no destination in code untraced, and the traced code keeps running. The same happens when the agent address and a project name are both set. The source comment says the environment variable name is generic enough to be set by accident.
- **`user_id` goes on the root run.** The docs say to put it on the trace's root run. It is the end user of your application, not a LangSmith account.
- **LangSmith's agents and environments are a separate idea.** An agent has environments (Production, Staging, Development and Local), and each environment has its own trace storage. Older fields such as `project_name` and `session_id` still point at that storage. That `session_id` is the project, which is not the same use as the thread key above.

## A2A: who chooses the id
The A2A page describes `contextId` as server-generated. A client cannot choose the id that groups its tasks. That is why we keep our own session id as the LangSmith thread and the LangGraph `thread_id`, and treat any A2A task id as an extra label. This is our design choice, not something A2A requires.

## See Also
- [LangSmith Ids and Metadata](langsmith-ids-and-metadata.md)
- [Deep Agents Middleware Notes](deep-agents-middleware-notes.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
