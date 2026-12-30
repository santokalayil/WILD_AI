"""The route turns the agent's events into AG-UI events. A new event type must not be dropped silently (it did once,
when there was a second route that fell through on InterruptEvent): it has to be handled, or fail loudly."""

import typing
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient

from ask_agent.app import create_app
from ask_agent.port import (
    A2uiEvent,
    Agent,
    Event,
    InterruptEvent,
    ReasoningDelta,
    StatusEvent,
    SubagentFinished,
    SubagentStarted,
    TextDelta,
    TextEvent,
    ToolCall,
    ToolResult,
)

SAMPLES = {
    TextEvent: TextEvent("hi"),
    TextDelta: TextDelta("m1", "Hel"),
    ReasoningDelta: ReasoningDelta("r1", "Compare the months."),
    StatusEvent: StatusEvent("Working"),
    SubagentStarted: SubagentStarted("tools:r1", "helper"),
    SubagentFinished: SubagentFinished("tools:r1"),
    A2uiEvent: A2uiEvent({"version": "1.0", "createSurface": {"surfaceId": "s1"}}),
    InterruptEvent: InterruptEvent(id="i1", surface_id="s1"),
    ToolCall: ToolCall("c1", "get_sales", "{}"),
    ToolResult: ToolResult("c1", "ok"),
}


@dataclass(frozen=True)
class Mystery:
    """An event type the routes have never heard of."""


class Fixed(Agent):
    def __init__(self, event):
        self.event = event

    async def take_turn(self, session_id, message, renderer_capabilities=None, answers=None):
        yield self.event


def ag_ui(event):
    body = {
        "threadId": "t1",
        "runId": "r1",
        "state": {},
        "messages": [{"id": "m1", "role": "user", "content": "hi"}],
        "tools": [],
        "context": [],
        "forwardedProps": {},
    }
    return TestClient(create_app(Fixed(event))).post("/ag-ui", json=body).text


def test_the_samples_cover_every_event_type():
    assert set(SAMPLES) == set(typing.get_args(Event)), "a new event type needs a sample here, and handling in ag_ui.run_events"


@pytest.mark.parametrize("sample", SAMPLES.values(), ids=lambda e: type(e).__name__)
def test_every_event_type_goes_through_the_route_without_an_error(sample):
    assert "RUN_ERROR" not in ag_ui(sample)


def test_an_event_type_the_route_does_not_know_ends_the_run_with_an_error():
    text = ag_ui(Mystery())
    assert "RUN_ERROR" in text and "RUN_FINISHED" not in text
