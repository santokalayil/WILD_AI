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

Left for the next step, on purpose: the questions the agent asks the user (AG-UI interrupts). The old
POST /turn stream still carries everything.
"""

import json
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from a2ui.core.schema.v1_0 import A2uiRendererCapabilities

from ag_ui.core import (
    ActivitySnapshotEvent,
    BaseEvent,
    RunAgentInput,
    RunErrorEvent,
    RunFinishedEvent,
    RunStartedEvent,
    StepFinishedEvent,
    StepStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)

from ask_agent.logger import get_logger
from ask_agent.port import A2uiEvent, Agent, StatusEvent, TextDelta, TextEvent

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


def surface_id(message: dict) -> str | None:
    """The surface an A2UI message is about (createSurface, updateComponents, ...), or None."""
    for key, body in message.items():
        if key != "version" and isinstance(body, dict) and isinstance(body.get("surfaceId"), str):
            return body["surfaceId"]
    return None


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


async def run_events(
    agent: Agent, run_input: RunAgentInput, text: str, capabilities: dict[str, Any] | None = None
) -> AsyncIterator[BaseEvent]:
    """Run one turn of `agent` and yield it as AG-UI events.

    The thread id is the session id, so the agent keeps one conversation per thread.
    """
    thread_id, run_id = run_input.thread_id, run_input.run_id
    yield RunStartedEvent(thread_id=thread_id, run_id=run_id)

    open_id: str | None = None  # the message being written right now, if any
    piece_id: str | None = None  # the TextDelta id that open message belongs to
    step: str | None = None  # the status line shown as the current step, if any
    screens: dict[str, list[dict]] = {}  # the operations so far, per surface id

    try:
        async for event in agent.run_turn(thread_id, text, renderer_capabilities=capabilities):
            if isinstance(event, TextEvent):
                if open_id:
                    yield TextMessageEndEvent(message_id=open_id)
                    open_id = piece_id = None
                if event.text:
                    message_id = str(uuid4())
                    yield TextMessageStartEvent(message_id=message_id, role="assistant")
                    yield TextMessageContentEvent(message_id=message_id, delta=event.text)
                    yield TextMessageEndEvent(message_id=message_id)
            elif isinstance(event, TextDelta):
                if not event.text:
                    continue
                if open_id and piece_id != event.id:
                    yield TextMessageEndEvent(message_id=open_id)
                    open_id = piece_id = None
                if not open_id:
                    open_id, piece_id = str(uuid4()), event.id
                    yield TextMessageStartEvent(message_id=open_id, role="assistant")
                yield TextMessageContentEvent(message_id=open_id, delta=event.text)
            elif isinstance(event, StatusEvent):
                if not event.text:
                    continue
                if step:
                    yield StepFinishedEvent(step_name=step)
                step = event.text
                yield StepStartedEvent(step_name=step)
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
    except Exception:
        log.exception("ag-ui run failed (thread %s)", thread_id)
        if open_id:
            yield TextMessageEndEvent(message_id=open_id)
        if step:
            yield StepFinishedEvent(step_name=step)
        yield RunErrorEvent(message="The agent failed this turn.")  # never the exception text
        return

    if open_id:
        yield TextMessageEndEvent(message_id=open_id)
    if step:
        yield StepFinishedEvent(step_name=step)
    yield RunFinishedEvent(thread_id=thread_id, run_id=run_id)
