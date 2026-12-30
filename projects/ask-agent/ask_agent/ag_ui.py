"""Our turn events, spoken as AG-UI.

Step 1 of the move to AG-UI (see the wiki article on the protocol map): the same agent, its text now
leaves as standard AG-UI events. AG-UI is the link between the agent and the page; it has its own
events for a run starting and finishing, and for a chat message being written in pieces.

Left for the next steps, on purpose: A2UI screens (they will ride in an ACTIVITY_SNAPSHOT), status lines,
and the questions the agent asks the user (AG-UI interrupts). Until then those events are dropped here;
the old POST /turn stream still carries all of them.
"""

from collections.abc import AsyncIterator
from uuid import uuid4

from ag_ui.core import (
    BaseEvent,
    RunAgentInput,
    RunErrorEvent,
    RunFinishedEvent,
    RunStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)

from ask_agent.logger import get_logger
from ask_agent.port import Agent, TextDelta, TextEvent

log = get_logger(__name__)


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


async def run_events(agent: Agent, run_input: RunAgentInput, text: str) -> AsyncIterator[BaseEvent]:
    """Run one turn of `agent` and yield it as AG-UI events.

    The thread id is the session id, so the agent keeps one conversation per thread.
    """
    thread_id, run_id = run_input.thread_id, run_input.run_id
    yield RunStartedEvent(thread_id=thread_id, run_id=run_id)

    open_id: str | None = None  # the message being written right now, if any
    piece_id: str | None = None  # the TextDelta id that open message belongs to

    try:
        async for event in agent.run_turn(thread_id, text):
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
            # StatusEvent and A2uiEvent: next steps.
    except Exception:
        log.exception("ag-ui run failed (thread %s)", thread_id)
        if open_id:
            yield TextMessageEndEvent(message_id=open_id)
        yield RunErrorEvent(message="The agent failed this turn.")  # never the exception text
        return

    if open_id:
        yield TextMessageEndEvent(message_id=open_id)
    yield RunFinishedEvent(thread_id=thread_id, run_id=run_id)
