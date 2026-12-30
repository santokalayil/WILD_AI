"""Both routes turn the agent's events into their own stream. A new event type must not be dropped silently by one
of them (that is how /turn once crashed on InterruptEvent): it has to be handled, or fail loudly."""

import typing
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient

from ask_agent.app import create_app
from ask_agent.port import A2uiEvent, Agent, Event, InterruptEvent, StatusEvent, TextDelta, TextEvent

SAMPLES = {
    TextEvent: TextEvent("hi"),
    TextDelta: TextDelta("m1", "Hel"),
    StatusEvent: StatusEvent("Working"),
    A2uiEvent: A2uiEvent({"version": "1.0", "createSurface": {"surfaceId": "s1"}}),
    InterruptEvent: InterruptEvent(id="i1", surface_id="s1"),
}


@dataclass(frozen=True)
class Mystery:
    """An event type the routes have never heard of."""


class Fixed(Agent):
    def __init__(self, event):
        self.event = event

    async def take_turn(self, session_id, message, renderer_capabilities=None, answers=None):
        yield self.event


def turn(event):
    return TestClient(create_app(Fixed(event))).post("/turn", json={"session_id": "s", "message": "hi"}).text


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
    assert set(SAMPLES) == set(typing.get_args(Event)), "a new event type needs a sample here, and handling in both routes"


@pytest.mark.parametrize("sample", SAMPLES.values(), ids=lambda e: type(e).__name__)
def test_every_event_type_goes_through_both_routes_without_an_error(sample):
    assert "event: error" not in turn(sample)
    assert "RUN_ERROR" not in ag_ui(sample)


def test_an_event_type_that_the_turn_route_does_not_know_is_an_error_not_a_crash_or_a_silent_drop():
    text = turn(Mystery())
    assert "event: error" in text and "event: done" in text


def test_an_event_type_that_the_ag_ui_route_does_not_know_ends_the_run_with_an_error():
    text = ag_ui(Mystery())
    assert "RUN_ERROR" in text and "RUN_FINISHED" not in text
