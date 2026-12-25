import asyncio
import json

from ask_ui.demo import DemoTurnRunner
from ask_ui.port import A2uiEvent, TextEvent, TurnRunner

ACTION = {
    "version": "1.0",
    "action": {
        "name": "provide_customer_name",
        "surfaceId": "s",
        "sourceComponentId": "b",
        "timestamp": "2026-12-25T03:01:45.074Z",
        "context": {"customer_name": "santo"},
    },
}


def run(runner, message):
    async def collect():
        return [e async for e in runner.run_turn("s1", message)]

    return asyncio.run(collect())


def surface_of(events):
    return next(e.message for e in events if isinstance(e, A2uiEvent))["createSurface"]


def test_is_a_turn_runner():
    assert issubclass(DemoTurnRunner, TurnRunner)


def test_a_text_turn_asks_for_the_customer_with_a_form():
    events = run(DemoTurnRunner(), "give me customer details")
    assert isinstance(events[0], TextEvent)
    buttons = [c for c in surface_of(events)["components"] if c["component"] == "Button"]
    assert buttons[0]["action"]["event"]["name"] == "provide_customer_name"


def test_every_form_gets_a_new_surface_id():
    runner = DemoTurnRunner()
    first = surface_of(run(runner, "a"))["surfaceId"]
    second = surface_of(run(runner, "b"))["surfaceId"]
    assert first != second


def test_the_action_reply_uses_the_submitted_name():
    events = run(DemoTurnRunner(), json.dumps(ACTION))
    assert len(events) == 1 and isinstance(events[0], TextEvent)
    assert "santo" in events[0].text


def test_the_submit_button_is_blocked_while_the_name_is_empty():
    events = run(DemoTurnRunner(), "give me customer details")
    button = next(c for c in surface_of(events)["components"] if c["component"] == "Button")
    check = button["@checks"][0]["condition"]
    assert check["@call"] == "required"
    assert check["args"]["value"] == {"@path": "/form/customer"}
