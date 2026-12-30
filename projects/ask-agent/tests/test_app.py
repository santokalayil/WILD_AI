import json

import pytest
from fastapi.testclient import TestClient

from ask_agent.app import create_app
from ask_agent.port import A2uiEvent, Agent, InterruptEvent, StatusEvent, TextDelta, TextEvent


class Scripted(Agent):
    """Replies with fixed events and records what it was asked."""

    def __init__(self, events=None, fail=False):
        self.events = events or []
        self.fail = fail
        self.calls = []
        self.capabilities = []

    async def take_turn(self, session_id, message, renderer_capabilities=None, answers=None):
        self.calls.append((session_id, message))
        self.capabilities.append(renderer_capabilities)
        for event in self.events:
            yield event
        if self.fail:
            raise RuntimeError("secret detail that must not leak")


def read_sse(response):
    out = []
    for block in response.text.replace("\r\n", "\n").strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.split("\n") if not line.startswith(":"))
        out.append((fields["event"], json.loads(fields["data"])))
    return out


def post(agent, body):
    return TestClient(create_app(agent)).post("/turn", json=body)


def test_streams_text_then_a2ui_then_done():
    agent = Scripted([TextEvent("hi"), A2uiEvent({"version": "1.0", "createSurface": {}})])
    response = post(agent, {"session_id": "s1", "message": "hello"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert read_sse(response) == [
        ("text", {"text": "hi"}),
        ("a2ui", {"version": "1.0", "createSurface": {}}),
        ("done", {}),
    ]


def test_the_agent_gets_the_session_and_the_message():
    agent = Scripted()
    post(agent, {"session_id": "s1", "message": "hello"})
    assert agent.calls == [("s1", "hello")]


def test_a_failing_agent_gives_an_error_event_without_leaking_details():
    response = post(Scripted([TextEvent("partial")], fail=True), {"session_id": "s", "message": "m"})
    events = read_sse(response)
    assert events[0] == ("text", {"text": "partial"})
    assert events[1] == ("error", {"message": "The agent failed this turn."})
    assert events[-1] == ("done", {})
    assert "secret" not in response.text


@pytest.mark.parametrize(
    "body",
    [{}, {"session_id": "s"}, {"message": "m"}, {"session_id": "", "message": "m"}, {"session_id": "s", "message": ""}],
)
def test_bad_requests_are_rejected_before_streaming(body):
    assert post(Scripted(), body).status_code == 422


CAPS = {"1.0": {"supportedCatalogIds": ["https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"]}}


def test_the_agent_gets_the_renderer_capabilities_of_this_turn():
    agent = Scripted()
    post(agent, {"session_id": "s1", "message": "hello", "renderer_capabilities": CAPS})
    assert agent.capabilities == [CAPS]


def test_a_turn_without_capabilities_reaches_the_agent_as_none():
    agent = Scripted()
    post(agent, {"session_id": "s1", "message": "hello"})
    assert agent.capabilities == [None]


def test_capabilities_of_the_wrong_shape_get_a_422_and_the_agent_is_not_called():
    agent = Scripted()
    response = post(agent, {"session_id": "s1", "message": "hello", "renderer_capabilities": {"1.0": {}}})
    assert response.status_code == 422
    assert agent.calls == []


def test_streamed_pieces_and_status_lines_have_their_own_event_names():
    agent = Scripted([StatusEvent("Looking up the customer…"), TextDelta("m1", "Hel"), TextDelta("m1", "lo")])
    assert read_sse(post(agent, {"session_id": "s1", "message": "hi"})) == [
        ("status", {"text": "Looking up the customer…"}),
        ("text_delta", {"id": "m1", "text": "Hel"}),
        ("text_delta", {"id": "m1", "text": "lo"}),
        ("done", {}),
    ]


def test_the_old_stream_leaves_out_the_interrupt_it_has_no_event_for():
    """The form is enough for /turn: the answer comes back as the click, as before."""
    form = {"version": "1.0", "createSurface": {"surfaceId": "f"}}
    response = post(Scripted([A2uiEvent(form), InterruptEvent(id="i1")]), {"session_id": "s", "message": "hi"})
    assert [name for name, _ in read_sse(response)] == ["a2ui", "done"]
