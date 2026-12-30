"""The port: what any agent behind this server must offer, whichever engine runs it."""

import json
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TextEvent:
    """Chat text for the transcript."""

    text: str


@dataclass(frozen=True)
class TextDelta:
    """A piece of a chat message that is still being written. Pieces with the same `id` are
    appended to one message, in order. (Same idea as A2A's `append` on an artifact chunk.)"""

    id: str
    text: str
    run: str | None = None  # the sub-agent run that wrote it (see `SubagentStarted`); None for the main agent


@dataclass(frozen=True)
class ReasoningDelta:
    """A piece of the model's reasoning *summary* (the provider writes it; it is not the raw chain of thought).
    Pieces with the same `id` belong to one block. It is shown while the run lasts and is not part of the transcript."""

    id: str
    text: str
    run: str | None = None  # the sub-agent run that wrote it; None for the main agent


@dataclass(frozen=True)
class StatusEvent:
    """A short line about what the agent is doing now ("Looking up the customer…"). Not part of the transcript.

    `kind` says what the line is, so a page can give each kind its own icon: "model" (the model is thinking),
    "tool" (a tool was called), "subagent" (a sub-agent was asked) or "update" (a tool reported progress). It is a
    display hint, so it is left out of the comparison. `run` is the sub-agent run it belongs to, None for the main agent."""

    text: str
    kind: str = field(default="update", compare=False)
    run: str | None = None


@dataclass(frozen=True)
class SubagentStarted:
    """A sub-agent run has begun. Everything it says, thinks or does after this carries its `run`, so a page can
    say who said what. `run` is opaque and unique for one invocation (two invocations of the same sub-agent have two
    runs); `name` is the sub-agent's name; `parent` is the run it was started from, if it is itself a sub-agent's work.
    `call` is the id of the tool call that asked it, and `task` is what it was asked, as the model wrote it (cut if very
    long): they tell two runs of one sub-agent apart. Both are None when the stream gave no such call.
    The same idea as AG-UI's SUBAGENT_STARTED."""

    run: str
    name: str
    parent: str | None = None
    call: str | None = None
    task: str | None = None


@dataclass(frozen=True)
class SubagentFinished:
    """A sub-agent run is over."""

    run: str


@dataclass(frozen=True)
class ToolCall:
    """A tool was called. `args` is the arguments as JSON text, cut if very long. `run` is the sub-agent run that made
    the call, or None for the main agent. The same idea as AG-UI's TOOL_CALL_START, ARGS and END, sent together."""

    id: str
    name: str
    args: str
    run: str | None = None


@dataclass(frozen=True)
class ToolResult:
    """What a tool gave back for the call with this id, as text, cut if very long. The same idea as AG-UI's
    TOOL_CALL_RESULT. A tool that draws a widget has no result: the widget is the result."""

    id: str
    content: str
    run: str | None = None


@dataclass(frozen=True)
class A2uiEvent:
    """One A2UI wire message (createSurface, updateComponents, ...) for the renderer."""

    message: dict[str, Any]


@dataclass(frozen=True)
class InterruptEvent:
    """The run is paused until the user answers. The form to show came just before as an `A2uiEvent`.

    Same idea as an AG-UI interrupt, and the answer to it goes back the same way: as the click on that form
    (see `ANSWER_EVENT`). `response_schema` is the JSON Schema of the answer the agent will accept."""

    id: str
    response_schema: dict[str, Any] | None = None
    reason: str = "input_required"  # the word A2A uses for a task that waits for the user
    surface_id: str | None = None  # the surface of the form that asks it, so a page can tell the forms apart


# Adding a type here: handle it in `ag_ui.run_events` and add a sample to tests/test_events_handled.py.
# That function ends in `assert_never`, so a type checker (and that test) say where one was missed.
Event = TextEvent | TextDelta | ReasoningDelta | StatusEvent | SubagentStarted | SubagentFinished | ToolCall | ToolResult | A2uiEvent | InterruptEvent

# The name of the event a form's button sends when clicked: the user's answer to a paused run.
ANSWER_EVENT = "user_answer"
# The name of the event a form's Skip button sends: the user walks away from the question without answering.
# The page turns it into a `cancelled` resume entry; a client that sends the click as a message is still understood.
CANCEL_EVENT = "user_cancel"


class ResumeError(Exception):
    """The answers do not match the questions that are open. The text is ours and safe to show the client."""


class Agent(ABC):
    """Every adapter (the demo agent, a Deep Agent, ...) inherits from this.

    An adapter writes `take_turn`, and `open_questions` if it ever asks the user something. The rules about
    answering those questions live here, in `run_turn`, so every adapter follows them and none has to copy them.
    """

    async def run_turn(
        self,
        session_id: str,
        message: str,
        renderer_capabilities: dict[str, Any] | None = None,
        answers: dict[str, dict[str, Any]] | None = None,
    ) -> AsyncIterator[Event]:
        """Run one turn and stream its events. Callers use this, not `take_turn`.

        `message` is either the user's text or, when the user clicked a button in a
        form, the JSON text of the A2UI `action` message. `renderer_capabilities` is what the
        client says it can draw for this turn (A2UI `{"1.0": {"supportedCatalogIds": [...]}}`),
        or None when it sent nothing.

        `answers` is the other way to answer questions the agent asked (see `InterruptEvent`): the answer to
        each open question, by its interrupt id (`cancelled()` for one the user walked away from). When it is
        given, `message` is not used. It must cover every open question and nothing else, or this raises
        `ResumeError` before the adapter runs anything, and the questions stay open. A missing answer is not
        "abandoned" (the AG-UI spec is explicit), and an unknown id means the client is answering something else.

        Typed text while questions are open means the user walked away from them. Refusing it ("answer the form
        first") leaves a user who never clicks a button stuck, and matching words like "cancel" breaks on "never
        mind" or another language. So the questions are skipped first, exactly as the Skip button does, and the
        text then runs as the next turn. If the skip makes the agent ask something new, the text is not run on
        top of that new question and has to be typed again. A click (an A2UI action message) is not a walk away:
        the adapter reads it itself.
        """
        if answers is not None:
            pending = await self.open_questions(session_id)
            if not pending:
                raise ResumeError("Nothing is waiting for an answer.")
            if set(answers) != pending:
                raise ResumeError("The resume must answer every open question, and only those.")
        elif parse_action(message) is None and (pending := await self.open_questions(session_id)):
            skipped = {question: cancelled() for question in pending}
            async for event in self.take_turn(session_id, "", renderer_capabilities, skipped):  # `message` is unused with answers
                yield event
            if await self.open_questions(session_id):
                return
        async for event in self.take_turn(session_id, message, renderer_capabilities, answers):
            yield event

    async def open_questions(self, session_id: str) -> set[str]:
        """The ids of the questions this session is waiting on. An adapter that never asks keeps this default."""
        return set()

    @abstractmethod
    def take_turn(
        self,
        session_id: str,
        message: str,
        renderer_capabilities: dict[str, Any] | None = None,
        answers: dict[str, dict[str, Any]] | None = None,
    ) -> AsyncIterator[Event]:
        """The adapter's own turn, with the same arguments as `run_turn`. When `answers` is given, `run_turn`
        has already checked that it matches `open_questions`, so the adapter can resume with it."""


def parse_action(message: str) -> dict[str, Any] | None:
    """Return the `action` payload if `message` is an A2UI action message, else None."""
    try:
        data = json.loads(message)
    except ValueError:
        return None
    if isinstance(data, dict) and isinstance(data.get("action"), dict):
        return data["action"]
    return None


def cancelled() -> dict[str, Any]:
    """The answer to a question the user walked away from. It goes in `answers` like any other answer."""
    return {"cancelled": True}


def action_message(name: str, context: dict[str, Any]) -> str:
    """The JSON text of an A2UI `action` message, as the page sends it for a click. This is how an answer that
    came another way (an AG-UI `resume`) is handed to `run_turn`, so the agent has one way in."""
    return json.dumps({"version": "1.0", "action": {"name": name, "context": context}})


def surface_id(message: dict) -> str | None:
    """The surface an A2UI message is about (createSurface, updateComponents, ...), or None."""
    for key, body in message.items():
        if key != "version" and isinstance(body, dict) and isinstance(body.get("surfaceId"), str):
            return body["surfaceId"]
    return None
