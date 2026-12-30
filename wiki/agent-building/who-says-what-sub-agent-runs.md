# Who Says What: Telling Sub-Agent Runs Apart

> Sources: Local probes against the demo bundle's agent and the ask-ui page, 2026-12-30; AG-UI sub-agent events and fields from the installed `ag_ui` Python and `@ag-ui` JavaScript packages, 2026-12-30; a real-model spike on how a run links to the call that asked it, 2026-12-30
> Raw: [Sub-agent attribution probes and docstrings](../../raw/agent-building/2026-12-30-subagent-who-says-what.md)
> Updated: 2026-12-30

## Overview

Status: built and committed in ask-agent and ask-ui (2026-12-30), including numbering runs that share a name and showing what each run was asked. When the main agent hands work to a sub-agent, the stream carries that sub-agent's words, reasoning and tool steps mixed in with the main agent's. We show them, and say who is speaking, using AG-UI's own sub-agent events instead of an event of our own. A run is told apart by the last part of the stream's namespace, and its name comes from the message metadata. Each writer (the main agent or one run) keeps its own open message, reasoning block and step, because two sub-agents can write at the same time and their pieces arrive mixed.

## How a run is told apart in the stream

With `subgraphs=True` and the v2 stream, every part says where it came from. The main agent's parts have an empty `ns` and no `lc_agent_name`. A sub-agent's parts have an `ns` that ends in `tools:<task id>`, unique for that one invocation, and the sub-agent's name in the message metadata as `lc_agent_name`. Two invocations of the same sub-agent have two different ids. A sub-agent started from a sub-agent has a longer `ns`; the part before the last one is its parent.

Two things to know:

- **The name arrives with the first message.** The step that starts the sub-agent's first model turn arrives before any message of it, so no name is known yet. Such a line is shown as the main agent's. Only the model-step line ("Thinking…") is affected, and that one is never kept in the list.
- **The `tasks` input of the main agent's tools step is the tool call.** It is a list whose items are the calls (name, args, call id). For a `task` call the args hold the question as `description` and the sub-agent's name as `subagent_type`. We take the name from `lc_agent_name`, as before; `subagent_type` would give it earlier (before the first message), which is not built.

## What AG-UI already provides

The installed AG-UI package has the whole model, so no custom event was needed:

- `SUBAGENT_STARTED` carries the run id, the name and, optionally, a parent run, and `SUBAGENT_FINISHED` and `SUBAGENT_ERROR` end it.
- Text, reasoning, step and activity events carry an optional `subagent_run_id`. "Absent means the parent agent." The run id is an opaque handle for one invocation, not a name.
- The text message start event also has a `name`, so even a client that ignores runs can label a message.
- The JavaScript client has a hook for each of the three events, and every event also has a free `metadata` field.

## What we send, and what the page does

The agent announces a run when its first message arrives, marks everything it produces with the run id, and ends every run when the turn ends. A step line also carries `metadata.kind`: `model`, `tool`, `subagent` (asking a sub-agent) or `update` (a tool reported progress).

The page keeps a map from run id to name. A sub-agent's words become their own message with the name and an agent icon above it. Reasoning blocks are listed under the name of who thought them (the main agent is "Agent"), up to twelve blocks per turn and the newest 1500 characters of each. Each step line gets an icon from its kind, and a line with no kind gets a dot. The icons are drawn inside the page, so nothing is loaded.

## Two runs of one sub-agent

Ask for two customers and the main agent calls the same sub-agent twice in parallel. The runs have different ids and the same name, so the page showed two bubbles both labelled "sales-analyst", and the steps list showed two identical lines. Two things were added.

**Numbering, done by the page.** The runs of one name within a turn read "sales-analyst #1", "#2", in the order the runs began; a name that ran once stays plain, and the count starts again on the next question. The page does it because the agent cannot know a run will be repeated until the second one starts, and AG-UI's `description` is "What this subagent is for, for a consumer to display.", which is the same for every run of that sub-agent.

**What each run was asked.** The spike showed the link is exact and needs no guessing from message order. LangGraph starts the main agent's tools step for each `task` call before the sub-agent speaks, that step's input is the call (with its id and the question), and the run id is `tools:<that step's id>`. The agent keeps the call and the question per run and puts them on the start event: the call id in `parent_tool_call_id`, which AG-UI describes as letting a consumer "tie the subagent to the call", and the question in `metadata.task`. AG-UI has no field for the question itself, so `metadata.task` is our own convention; a client that ignores it loses nothing. The question is cut at 240 characters. The page shows it next to the name ("sales-analyst #1 · kunjumon"), in the message and in the reasoning list.

In the real browser run the call for Sajan was made first, yet the run that began speaking first was kunjumon's, and it got #1. The number follows the order runs begin, and the question beside it says which customer it is.

## Why each writer has its own state

Two crashes and one bad display came from treating the stream as one writer:

- **The closed reader.** The stream reader closed a message's A2UI reader when a different message started. With two sub-agents writing at once, the next piece of the first message hit the closed reader and the whole run failed with "The response stream is closed.", which we also reproduced offline. Each message now keeps its reader until the turn ends.
- **Fragmented messages.** The AG-UI adapter allowed one open message and one open reasoning block at a time, so mixed pieces would have ended and restarted messages many times. It now keeps one set per writer, and an event of one writer never ends another's.
- **The newest-only reasoning box.** With seven blocks inside one second the page showed only the newest, once a block of 4 characters. The block in the chat now keeps each block under its writer.

## Decisions and their reasons

- **Sub-agent words are shown, not hidden.** An earlier fix hid them so they would not be mistaken for the main agent's answer. The owner wanted them, with the speaker, so they are shown again, marked with their run. A form a sub-agent writes as text is still not the turn's form: the turn's answer is the main agent's last message.
- **Only sub-agents are labelled.** The main agent is the one the user talks to, so its messages carry no name.
- **The question goes in `metadata.task`, not `description`.** `description` is about the sub-agent, not the run; using it for the question would be wrong for any client that reads it as intended.
- **The call link is sent but the page does not use it yet.** The page now gets tool-call events (see the article on tool calls in the chat), but it does not join a call row to a run through `parent_tool_call_id`: it reads the question from `metadata.task`, and a sub-agent's call row carries the run's label instead. The link is there for a client that joins them.
- **Steps are not labelled with the sub-agent's name.** They have an icon for their kind; the words of the line already say what was done.
- **A kind on the step, not a new event.** `metadata` on the step event carries it, so a client that does not know it still shows the line.

## Limits

- Nested sub-agents are tested but were not run live.
- A remote A2A sub-agent shows only the outer task call from our side.
- A line that comes before a run's first message is shown as the main agent's.
- The question is whatever text the model wrote as the call's `description`; a model that writes a long one gets it cut at 240 characters, and a run with no matching call (for example one started some other way) shows its name only.
- Numbers follow the order runs begin speaking, not the order the calls were made.

## See Also

- [Showing the Model's Reasoning in the Chat](live-reasoning-in-the-chat.md)
- [Tool Calls in the Chat](tool-calls-in-the-chat.md)
- [Streaming an Agent Turn](streaming-agent-turns.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [Moving to AG-UI](moving-to-ag-ui.md)
