"""The port: what any agent behind this server must offer, whichever engine runs it."""

import json
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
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


@dataclass(frozen=True)
class StatusEvent:
    """A short line about what the agent is doing now ("Looking up the customer…"). Not part of the transcript."""

    text: str


@dataclass(frozen=True)
class A2uiEvent:
    """One A2UI wire message (createSurface, updateComponents, ...) for the renderer."""

    message: dict[str, Any]


Event = TextEvent | TextDelta | StatusEvent | A2uiEvent


class Agent(ABC):
    """Every adapter (the demo agent, a Deep Agent, ...) inherits from this."""

    @abstractmethod
    def run_turn(
        self, session_id: str, message: str, renderer_capabilities: dict[str, Any] | None = None
    ) -> AsyncIterator[Event]:
        """Run one turn and stream its events.

        `message` is either the user's text or, when the user clicked a button in a
        form, the JSON text of the A2UI `action` message. `renderer_capabilities` is what the
        client says it can draw for this turn (A2UI `{"1.0": {"supportedCatalogIds": [...]}}`),
        or None when it sent nothing.
        """


def parse_action(message: str) -> dict[str, Any] | None:
    """Return the `action` payload if `message` is an A2UI action message, else None."""
    try:
        data = json.loads(message)
    except ValueError:
        return None
    if isinstance(data, dict) and isinstance(data.get("action"), dict):
        return data["action"]
    return None
