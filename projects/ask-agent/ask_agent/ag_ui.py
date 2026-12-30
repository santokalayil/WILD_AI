"""Our turn events, spoken as AG-UI.

The move to AG-UI (see the wiki article on the protocol map and the step log). AG-UI is the link between
the agent and the page. Our turn events leave as its standard events:

- Step 1, text: a run starting and finishing, and each chat message written in pieces.
- Step 2, screens and progress:
  - An A2UI screen leaves as an ACTIVITY_SNAPSHOT of type "a2ui-surface" with its operations under
    content.a2ui_operations, the convention used across the AG-UI ecosystem (the AG-UI repo's A2UI
    middleware, assistant-ui, AG2). The operations are our own A2UI 1.0 messages; that middleware writes
    v0.9 unless told otherwise, so we do not use it.
  - A snapshot says "replace what you have for this id", so the operations of one screen build up in one
    snapshot per message and each snapshot can be replayed on its own. The id includes the run id, so a
    surface id the model reuses in a later run does not overwrite the earlier screen.
  - A status line ("Drawing a chart") is a step: it starts when the line arrives and finishes when the next
    line arrives or the run ends. Status lines are not part of the transcript, and neither are steps.

- Reasoning: when the model's reasoning summary streams, each block leaves as REASONING_START, REASONING_MESSAGE_START
  (role "reasoning"), a REASONING_MESSAGE_CONTENT per piece, then REASONING_MESSAGE_END and REASONING_END. A block is
  closed as soon as anything else happens (another kind of event, another reasoning id, the end of the run, an
  error), so reasoning never interleaves with other events. It is not a chat message and is not kept in the transcript.
- Step 3, questions for the user:
  - What the page can draw arrives as one `context` entry (see CAPABILITIES_CONTEXT).
  - A question is an A2UI form (a snapshot, as above) plus an interrupt: the run finishes with
    `outcome: interrupt`, carrying the pause's id and the JSON Schema of the answer. This is how AG-UI
    says "the run is paused until the user answers", the same as A2A's input-required.
  - The answer is the next run's `resume`: one entry per open question, by interrupt id (resolved with the
    answer as payload, or cancelled when the user skipped it). `resume_answers` turns the list into the
    `answers` map that `Agent.run_turn` takes, and the port checks it covers exactly the open questions.
- Who says what: a sub-agent run is announced with SUBAGENT_STARTED (its run id, its name, the run it came from), and
  every event it produces (its words, reasoning and steps) carries `subagentRunId`; SUBAGENT_FINISHED ends it. The
  main agent's events carry none. Writers can talk at the same time (two sub-agents at once), so each writer keeps its
  own open message, reasoning block and step, and one writer's event never ends another's. A step also carries
  `metadata.kind` ("model", "tool", "subagent" or "update") so a page can give each kind its own icon.
"""

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, assert_never
from uuid import uuid4

from a2ui.core.schema.v1_0 import A2uiRendererCapabilities

from ag_ui.core import (
    ActivitySnapshotEvent,
    BaseEvent,
    Interrupt,
    RunAgentInput,
    RunErrorEvent,
    RunFinishedEvent,
    RunFinishedInterruptOutcome,
    ReasoningEndEvent,
    ReasoningMessageContentEvent,
    ReasoningMessageEndEvent,
    ReasoningMessageStartEvent,
    ReasoningStartEvent,
    RunStartedEvent,
    StepFinishedEvent,
    StepStartedEvent,
    SubagentFinishedEvent,
    SubagentStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
    ToolCallArgsEvent,
    ToolCallEndEvent,
    ToolCallResultEvent,
    ToolCallStartEvent,
)

from ask_agent.logger import get_logger
from ask_agent.port import (
    A2uiEvent,
    Agent,
    InterruptEvent,
    ReasoningDelta,
    ResumeError,
    StatusEvent,
    SubagentFinished,
    SubagentStarted,
    TextDelta,
    TextEvent,
    ToolCall,
    ToolResult,
    cancelled,
    surface_id,
)

log = get_logger(__name__)


A2UI_ACTIVITY = "a2ui-surface"

# AG-UI has no field for what a page can draw. Its `context` list is "more things the app tells the agent", so
# the page puts one entry here: this description, and the A2UI capabilities as JSON text in the value
# ({"1.0": {"supportedCatalogIds": [...]}}). Our own choice, not part of AG-UI or A2UI.
CAPABILITIES_CONTEXT = "A2UI renderer capabilities"


def renderer_capabilities(run_input: RunAgentInput) -> dict[str, Any] | None:
    """What the page said it can draw, or None when it said nothing. Raises ValueError when it said something
    that is not A2UI capabilities, so the caller can answer 422."""
    for entry in run_input.context:
        if entry.description != CAPABILITIES_CONTEXT:
            continue
        try:
            value = json.loads(entry.value)
            if not isinstance(value, dict):
                raise ValueError("capabilities must be a JSON object")
            A2uiRendererCapabilities.model_validate(value)
        except ValueError as error:  # json errors and pydantic's validation errors are both ValueErrors
            raise ValueError(f"The {CAPABILITIES_CONTEXT!r} entry is not valid: {error}") from error
        return value
    return None


def resume_answers(run_input: RunAgentInput) -> dict[str, dict[str, Any]] | None:
    """The user's answers to a paused run, by interrupt id, or None when this run is not a resume. Raises
    ValueError when the resume cannot be used, so the caller can answer 422.

    A `cancelled` entry (the user walked away from that question) becomes `cancelled()`; the agent tells the
    model and the run carries on. A resume wins over the user messages in the history: a client sends the whole history again, and the last
    user message in it is the question that started the paused run, not the answer. Whether the ids are the open
    ones is the agent's to check (it holds the checkpoint); sending the same entry twice is safe, as the spec
    asks, but two different answers for one id are refused."""
    if not run_input.resume:
        return None
    answers: dict[str, dict[str, Any]] = {}
    for entry in run_input.resume:
        if entry.status == "cancelled":  # the user walked away; the spec says no payload, so any is ignored
            answer = cancelled()
        elif isinstance(entry.payload, dict):
            answer = entry.payload
        else:
            raise ValueError("The resume payload must be a JSON object: the answer.")
        if answers.get(entry.interrupt_id, answer) != answer:
            raise ValueError(f"Two different answers were sent for interrupt {entry.interrupt_id!r}.")
        answers[entry.interrupt_id] = answer
    return answers


def last_user_text(run_input: RunAgentInput) -> str | None:
    """The text of the newest user message, or None when there is none."""
    for message in reversed(run_input.messages):
        if message.role != "user":
            continue
        content = message.content
        if isinstance(content, str):
            return content or None
        # A user message can also be a list of parts; the text parts are the words.
        text = "".join(getattr(part, "text", "") for part in content)
        return text or None
    return None


@dataclass
class _Writer:
    """What one writer (the main agent, or one sub-agent run) has open right now. Writers can talk at the same time,
    so each keeps its own open message, reasoning block and step: one writer's event never ends another's."""

    text: str | None = None  # the message being written, by its AG-UI id
    text_piece: str | None = None  # the TextDelta id that message belongs to
    think: str | None = None  # the reasoning block being written
    think_piece: str | None = None
    step: str | None = None  # the status line shown as this writer's current step


def attribution(run: str | None) -> dict[str, Any]:
    """The field every event of a sub-agent run carries; the main agent's carry none."""
    return {"subagent_run_id": run} if run else {}


def reasoning_end(message_id: str, run: str | None = None) -> list[BaseEvent]:
    """The two events that close a reasoning block."""
    return [ReasoningMessageEndEvent(message_id=message_id, **attribution(run)), ReasoningEndEvent(message_id=message_id, **attribution(run))]


def close_all(writers: dict[str | None, "_Writer"]) -> list[BaseEvent]:
    """Close whatever every writer still has open: its reasoning, its message, then its step."""
    out: list[BaseEvent] = []
    for run, writer in writers.items():
        if writer.think:
            out += reasoning_end(writer.think, run)
        if writer.text:
            out.append(TextMessageEndEvent(message_id=writer.text, **attribution(run)))
        if writer.step:
            out.append(StepFinishedEvent(step_name=writer.step, **attribution(run)))
    return out


async def run_events(
    agent: Agent,
    run_input: RunAgentInput,
    text: str,
    capabilities: dict[str, Any] | None = None,
    answers: dict[str, dict[str, Any]] | None = None,
) -> AsyncIterator[BaseEvent]:
    """Run one turn of `agent` and yield it as AG-UI events.

    The thread id is the session id, so the agent keeps one conversation per thread. `answers` are the
    answers to a paused run, by interrupt id (see `resume_answers`); `text` is not used then.
    """
    thread_id, run_id = run_input.thread_id, run_input.run_id
    yield RunStartedEvent(thread_id=thread_id, run_id=run_id)

    writers: dict[str | None, _Writer] = {}  # by run; None is the main agent
    names: dict[str, str] = {}  # sub-agent run -> its name
    screens: dict[str, list[dict]] = {}  # the operations so far, per surface id
    pauses: list[InterruptEvent] = []  # the questions the run is waiting on

    try:
        async for event in agent.run_turn(thread_id, text, renderer_capabilities=capabilities, answers=answers):
            if isinstance(event, SubagentStarted):
                names[event.run] = event.name
                # `parent_tool_call_id` is AG-UI's own link from a run to the call that asked it. What it was asked has no field
                # of its own (`description` is what the sub-agent is for, the same for every run of it), so it goes in
                # `metadata` under "task": our own convention, which a page may read or ignore.
                yield SubagentStartedEvent(
                    subagent_run_id=event.run,
                    name=event.name,
                    parent_subagent_run_id=event.parent,
                    parent_tool_call_id=event.call,
                    metadata={"task": event.task} if event.task else None,
                )
                continue
            if isinstance(event, SubagentFinished):
                yield SubagentFinishedEvent(subagent_run_id=event.run)
                continue
            if isinstance(event, ToolCall):
                # A call is sent whole (start, arguments, end together): the arguments are final by the time the tool runs,
                # and nothing of a writer's open message or step is touched, so the page's list of calls fills as they happen.
                who = attribution(event.run)
                yield ToolCallStartEvent(tool_call_id=event.id, tool_call_name=event.name, **who)
                yield ToolCallArgsEvent(tool_call_id=event.id, delta=event.args, **who)
                yield ToolCallEndEvent(tool_call_id=event.id, **who)
                continue
            if isinstance(event, ToolResult):
                yield ToolCallResultEvent(message_id=f"tool-result-{event.id}", tool_call_id=event.id, content=event.content, **attribution(event.run))
                continue
            run = getattr(event, "run", None)  # who wrote it: a sub-agent run, or the main agent (None)
            who = attribution(run)
            writer = writers.setdefault(run, _Writer())
            if writer.think and not (isinstance(event, ReasoningDelta) and event.id == writer.think_piece):
                for closing in reasoning_end(writer.think, run):  # this writer went on to something else
                    yield closing
                writer.think = writer.think_piece = None
            if isinstance(event, ReasoningDelta):
                if not event.text:
                    continue
                if not writer.think:
                    writer.think, writer.think_piece = str(uuid4()), event.id
                    yield ReasoningStartEvent(message_id=writer.think, **who)
                    yield ReasoningMessageStartEvent(message_id=writer.think, role="reasoning", **who)
                yield ReasoningMessageContentEvent(message_id=writer.think, delta=event.text, **who)
            elif isinstance(event, TextEvent):
                if writer.text:
                    yield TextMessageEndEvent(message_id=writer.text)
                    writer.text = writer.text_piece = None
                if event.text:
                    message_id = str(uuid4())
                    yield TextMessageStartEvent(message_id=message_id, role="assistant")
                    yield TextMessageContentEvent(message_id=message_id, delta=event.text)
                    yield TextMessageEndEvent(message_id=message_id)
            elif isinstance(event, TextDelta):
                if not event.text:
                    continue
                if writer.text and writer.text_piece != event.id:
                    yield TextMessageEndEvent(message_id=writer.text, **who)
                    writer.text = writer.text_piece = None
                if not writer.text:
                    writer.text, writer.text_piece = str(uuid4()), event.id
                    yield TextMessageStartEvent(message_id=writer.text, role="assistant", name=names.get(run) if run else None, **who)
                yield TextMessageContentEvent(message_id=writer.text, delta=event.text, **who)
            elif isinstance(event, StatusEvent):
                if not event.text:
                    continue
                if writer.step:
                    yield StepFinishedEvent(step_name=writer.step, **who)
                writer.step = event.text
                yield StepStartedEvent(step_name=writer.step, metadata={"kind": event.kind}, **who)
            elif isinstance(event, A2uiEvent):
                surface = surface_id(event.message)
                if surface is None:
                    log.warning("an A2UI message with no surface id was dropped")
                    continue
                screens.setdefault(surface, []).append(event.message)
                yield ActivitySnapshotEvent(
                    message_id=f"a2ui-surface-{run_id}-{surface}",
                    activity_type=A2UI_ACTIVITY,
                    content={"a2ui_operations": list(screens[surface])},
                    replace=True,
                )
            elif isinstance(event, InterruptEvent):
                pauses.append(event)
            else:
                assert_never(event)  # a new event type must be handled above; the run ends with an error, not a silent gap
    except Exception as error:
        log.exception("ag-ui run failed (thread %s)", thread_id)
        for closing in close_all(writers):
            yield closing
        if isinstance(error, ResumeError):  # our own sentence, written for the client; the questions stay open
            yield RunErrorEvent(message=str(error), code="invalid_resume")
        else:
            yield RunErrorEvent(message="The agent failed this turn.")  # never the exception text
        return

    for closing in close_all(writers):
        yield closing
    if pauses:  # not an error and not an answer: the run waits for the resume
        outcome = RunFinishedInterruptOutcome(
            type="interrupt",
            interrupts=[
                Interrupt(
                    id=p.id,
                    reason=p.reason,
                    response_schema=p.response_schema,
                    # which form asks it: a page with several open forms needs it to match answers to questions
                    metadata={"surfaceId": p.surface_id} if p.surface_id else None,
                )
                for p in pauses
            ],
        )
        yield RunFinishedEvent(thread_id=thread_id, run_id=run_id, outcome=outcome)
        return
    yield RunFinishedEvent(thread_id=thread_id, run_id=run_id)
