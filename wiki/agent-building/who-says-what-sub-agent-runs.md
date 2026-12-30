# Who Says What: Telling Sub-Agent Runs Apart

> Sources: Local probes against the demo bundle's agent and the ask-ui page, 2026-12-30; AG-UI sub-agent events and fields from the installed `ag_ui` Python and `@ag-ui` JavaScript packages, 2026-12-30
> Raw: [Sub-agent attribution probes and docstrings](../../raw/agent-building/2026-12-30-subagent-who-says-what.md)
> Updated: 2026-12-30

## Overview

Status: built and committed in ask-agent and ask-ui (2026-12-30). When the main agent hands work to a sub-agent, the stream carries that sub-agent's words, reasoning and tool steps mixed in with the main agent's. We show them, and say who is speaking, using AG-UI's own sub-agent events instead of an event of our own. A run is told apart by the last part of the stream's namespace, and its name comes from the message metadata. Each writer (the main agent or one run) keeps its own open message, reasoning block and step, because two sub-agents can write at the same time and their pieces arrive mixed.

## How a run is told apart in the stream

With `subgraphs=True` and the v2 stream, every part says where it came from. The main agent's parts have an empty `ns` and no `lc_agent_name`. A sub-agent's parts have an `ns` that ends in `tools:<task id>`, unique for that one invocation, and the sub-agent's name in the message metadata as `lc_agent_name`. Two invocations of the same sub-agent have two different ids. A sub-agent started from a sub-agent has a longer `ns`; the part before the last one is its parent.

Two things to know:

- **The name arrives with the first message.** The step that starts the sub-agent's first model turn arrives before any message of it, so no name is known yet. Such a line is shown as the main agent's. Only the model-step line ("Thinking…") is affected, and that one is never kept in the list.
- **Reading the `tasks` input does not work for the name.** In the probe the input of a tools task was a list, not a dict with a `tool_call`, so the name is taken from `lc_agent_name`.

## What AG-UI already provides

The installed AG-UI package has the whole model, so no custom event was needed:

- `SUBAGENT_STARTED` carries the run id, the name and, optionally, a parent run, and `SUBAGENT_FINISHED` and `SUBAGENT_ERROR` end it.
- Text, reasoning, step and activity events carry an optional `subagent_run_id`. "Absent means the parent agent." The run id is an opaque handle for one invocation, not a name.
- The text message start event also has a `name`, so even a client that ignores runs can label a message.
- The JavaScript client has a hook for each of the three events, and every event also has a free `metadata` field.

## What we send, and what the page does

The agent announces a run when its first message arrives, marks everything it produces with the run id, and ends every run when the turn ends. A step line also carries `metadata.kind`: `model`, `tool`, `subagent` (asking a sub-agent) or `update` (a tool reported progress).

The page keeps a map from run id to name. A sub-agent's words become their own message with the name and an agent icon above it. Reasoning blocks are listed under the name of who thought them (the main agent is "Agent"), up to twelve blocks per turn and the newest 1500 characters of each. Each step line gets an icon from its kind, and a line with no kind gets a dot. The icons are drawn inside the page, so nothing is loaded.

## Why each writer has its own state

Two crashes and one bad display came from treating the stream as one writer:

- **The closed reader.** The stream reader closed a message's A2UI reader when a different message started. With two sub-agents writing at once, the next piece of the first message hit the closed reader and the whole run failed with "The response stream is closed.", which we also reproduced offline. Each message now keeps its reader until the turn ends.
- **Fragmented messages.** The AG-UI adapter allowed one open message and one open reasoning block at a time, so mixed pieces would have ended and restarted messages many times. It now keeps one set per writer, and an event of one writer never ends another's.
- **The newest-only reasoning box.** With seven blocks inside one second the page showed only the newest, once a block of 4 characters. The block in the chat now keeps each block under its writer.

## Decisions and their reasons

- **Sub-agent words are shown, not hidden.** An earlier fix hid them so they would not be mistaken for the main agent's answer. The owner wanted them, with the speaker, so they are shown again, marked with their run. A form a sub-agent writes as text is still not the turn's form: the turn's answer is the main agent's last message.
- **Only sub-agents are labelled.** The main agent is the one the user talks to, so its messages carry no name.
- **Steps are not labelled with the sub-agent's name.** They have an icon for their kind; the words of the line already say what was done.
- **A kind on the step, not a new event.** `metadata` on the step event carries it, so a client that does not know it still shows the line.

## Limits

- Nested sub-agents are tested but were not run live.
- A remote A2A sub-agent shows only the outer task call from our side.
- A line that comes before a run's first message is shown as the main agent's.

## See Also

- [Showing the Model's Reasoning in the Chat](live-reasoning-in-the-chat.md)
- [Streaming an Agent Turn](streaming-agent-turns.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [Moving to AG-UI](moving-to-ag-ui.md)
