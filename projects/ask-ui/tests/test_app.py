import json

import pytest
from fastapi.testclient import TestClient

from ask_ui.app import create_app
from ask_ui.port import A2uiEvent, StatusEvent, TextDelta, TextEvent, TurnRunner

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


class Recorder(TurnRunner):
    def __init__(self, events=()):
        self.events = list(events)
        self.calls = []
        self.capabilities = []

    async def run_turn(self, session_id, message, renderer_capabilities=None):
        self.calls.append((session_id, message))
        self.capabilities.append(renderer_capabilities)
        for event in self.events:
            yield event


class Exploding(TurnRunner):
    async def run_turn(self, session_id, message, renderer_capabilities=None):
        raise RuntimeError("boom: secret detail")
        yield  # pragma: no cover  (makes this an async generator)


def sse(response):
    """Parse an event-stream body into (event, data) pairs."""
    pairs = []
    for block in response.text.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        if "data" in fields:
            pairs.append((fields.get("event", "message"), json.loads(fields["data"])))
    return pairs


def test_a_text_turn_streams_text_a2ui_and_done():
    wire = {"version": "1.0", "createSurface": {"surfaceId": "x", "catalogId": "c"}}
    runner = Recorder([TextEvent("hello"), A2uiEvent(wire)])
    response = TestClient(create_app(runner)).post(
        "/api/agent", json={"session_id": "s1", "text": "hi"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert sse(response) == [("text", {"text": "hello"}), ("a2ui", wire), ("done", {})]
    assert runner.calls == [("s1", "hi")]


def test_an_action_reaches_the_runner_as_json_text():
    runner = Recorder([TextEvent("ok")])
    response = TestClient(create_app(runner)).post(
        "/api/agent", json={"session_id": "s1", "renderer_message": ACTION}
    )
    assert response.status_code == 200
    assert len(runner.calls) == 1
    session_id, message = runner.calls[0]
    assert session_id == "s1" and json.loads(message) == ACTION
    assert sse(response)[-1] == ("done", {})


@pytest.mark.parametrize(
    "body",
    [
        {"session_id": "s1"},  # neither
        {"session_id": "s1", "text": "hi", "renderer_message": ACTION},  # both
        {"session_id": "", "text": "hi"},  # no session
        {"session_id": "s1", "renderer_message": {"version": "1.0", "action": {"name": "x"}}},
    ],
)
def test_bad_requests_are_rejected_before_streaming(body):
    runner = Recorder()
    response = TestClient(create_app(runner)).post("/api/agent", json=body)
    assert response.status_code == 422
    assert runner.calls == []


def test_a_failing_runner_gives_a_safe_error_event_then_done():
    response = TestClient(create_app(Exploding())).post(
        "/api/agent", json={"session_id": "s1", "text": "hi"}
    )
    assert response.status_code == 200
    events = sse(response)
    assert [name for name, _ in events] == ["error", "done"]
    assert "secret" not in response.text


def test_serves_the_built_frontend_after_the_api_routes(tmp_path):
    (tmp_path / "index.html").write_text("<h1>ask-ui</h1>")
    client = TestClient(create_app(Recorder(), frontend_dir=tmp_path))
    assert "<h1>ask-ui</h1>" in client.get("/").text
    assert client.post("/api/agent", json={"session_id": "s", "text": "x"}).status_code == 200


def test_without_a_frontend_build_the_root_is_not_found():
    assert TestClient(create_app(Recorder())).get("/").status_code == 404


CAPS = {"1.0": {"supportedCatalogIds": ["https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"]}}


def test_the_capabilities_of_a_typed_turn_reach_the_runner():
    runner = Recorder([TextEvent("ok")])
    TestClient(create_app(runner)).post(
        "/api/agent", json={"session_id": "s1", "text": "hi", "renderer_capabilities": CAPS}
    )
    assert runner.capabilities == [CAPS]


def test_the_capabilities_of_a_click_reach_the_runner_too():
    runner = Recorder([TextEvent("ok")])
    TestClient(create_app(runner)).post(
        "/api/agent", json={"session_id": "s1", "renderer_message": ACTION, "renderer_capabilities": CAPS}
    )
    assert runner.capabilities == [CAPS]


def test_a_turn_without_capabilities_reaches_the_runner_as_none():
    runner = Recorder([TextEvent("ok")])
    TestClient(create_app(runner)).post("/api/agent", json={"session_id": "s1", "text": "hi"})
    assert runner.capabilities == [None]


def test_capabilities_of_the_wrong_shape_get_a_422_and_no_turn_runs():
    runner = Recorder()
    response = TestClient(create_app(runner)).post(
        "/api/agent", json={"session_id": "s1", "text": "hi", "renderer_capabilities": {"1.0": {}}}
    )
    assert response.status_code == 422
    assert runner.calls == []


def test_streamed_pieces_and_status_lines_reach_the_page_under_their_own_names():
    runner = Recorder([StatusEvent("Drawing a chart\u2026"), TextDelta("m1", "Hel"), TextDelta("m1", "lo")])
    response = TestClient(create_app(runner)).post("/api/agent", json={"session_id": "s", "text": "hi"})
    assert sse(response) == [
        ("status", {"text": "Drawing a chart\u2026"}),
        ("text_delta", {"id": "m1", "text": "Hel"}),
        ("text_delta", {"id": "m1", "text": "lo"}),
        ("done", {}),
    ]
