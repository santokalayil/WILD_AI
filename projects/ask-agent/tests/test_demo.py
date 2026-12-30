import asyncio
import json

from fastapi.testclient import TestClient

from ask_agent.app import create_app
from ask_agent.demo import DemoAgent
from ask_agent.port import A2uiEvent, Agent, TextEvent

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


def run(agent, message):
    async def collect():
        return [e async for e in agent.run_turn("s1", message)]

    return asyncio.run(collect())


def surface_of(events):
    return next(e.message for e in events if isinstance(e, A2uiEvent))["createSurface"]


def test_is_an_agent():
    assert issubclass(DemoAgent, Agent)


def test_a_text_turn_asks_for_the_customer_with_a_form():
    events = run(DemoAgent(), "give me customer details")
    assert isinstance(events[0], TextEvent)
    buttons = [c for c in surface_of(events)["components"] if c["component"] == "Button"]
    assert buttons[0]["action"]["event"]["name"] == "provide_customer_name"


def test_every_form_gets_a_new_surface_id():
    agent = DemoAgent()
    first = surface_of(run(agent, "a"))["surfaceId"]
    second = surface_of(run(agent, "b"))["surfaceId"]
    assert first != second


def test_the_action_reply_uses_the_submitted_name():
    events = run(DemoAgent(), json.dumps(ACTION))
    assert len(events) == 1 and isinstance(events[0], TextEvent)
    assert "santo" in events[0].text


def test_it_runs_over_ag_ui_with_no_model_at_all():
    body = {
        "threadId": "t1",
        "runId": "r1",
        "state": {},
        "messages": [{"id": "m1", "role": "user", "content": "customer details"}],
        "tools": [],
        "context": [],
        "forwardedProps": {},
    }
    text = TestClient(create_app(DemoAgent())).post("/ag-ui", json=body).text
    assert "RUN_FINISHED" in text and "RUN_ERROR" not in text and "ACTIVITY_SNAPSHOT" in text
