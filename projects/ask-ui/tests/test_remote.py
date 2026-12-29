import asyncio
import json

import httpx2
import pytest

from ask_ui.config import runner_from_env
from ask_ui.demo import DemoTurnRunner
from ask_ui.port import A2uiEvent, StatusEvent, TextDelta, TextEvent, TurnRunner
from ask_ui.remote import AgentServerError, RemoteTurnRunner, read_sse

STREAM = (
    b'event: text\ndata: {"text": "Which customer?"}\n\n'
    b': keep-alive\n\n'
    b'event: a2ui\ndata: {"version": "1.0", "createSurface": {"surfaceId": "f1"}}\n\n'
    b'event: done\ndata: {}\n\n'
)


def sse_response(body: bytes, status: int = 200) -> httpx2.Response:
    return httpx2.Response(status, content=body, headers={"content-type": "text/event-stream"})


def runner_with(handler) -> RemoteTurnRunner:
    return RemoteTurnRunner("http://agent.test/", transport=httpx2.MockTransport(handler))


def collect(runner, message="hello", session="s1", renderer_capabilities=None):
    async def go():
        return [e async for e in runner.run_turn(session, message, renderer_capabilities=renderer_capabilities)]

    return asyncio.run(go())


def lines(text):
    async def gen():
        for line in text.split("\n"):
            yield line

    return gen()


def test_read_sse_pairs_each_event_with_its_data_and_skips_comments():
    async def go():
        return [item async for item in read_sse(lines(STREAM.decode()))]

    assert asyncio.run(go()) == [
        ("text", {"text": "Which customer?"}),
        ("a2ui", {"version": "1.0", "createSurface": {"surfaceId": "f1"}}),
        ("done", {}),
    ]


def test_is_a_turn_runner():
    assert issubclass(RemoteTurnRunner, TurnRunner)


def test_posts_the_session_and_message_to_the_turn_route():
    seen = []

    def handler(request):
        seen.append((request.method, str(request.url), json.loads(request.content)))
        return sse_response(STREAM)

    collect(runner_with(handler), message="hi", session="sess-9")
    assert seen == [("POST", "http://agent.test/turn", {"session_id": "sess-9", "message": "hi"})]


def test_replays_the_agents_events_in_order_and_stops_at_done():
    events = collect(runner_with(lambda request: sse_response(STREAM + b'event: text\ndata: {"text": "late"}\n\n')))
    assert events == [
        TextEvent("Which customer?"),
        A2uiEvent({"version": "1.0", "createSurface": {"surfaceId": "f1"}}),
    ]


def test_an_error_event_from_the_agent_raises():
    body = b'event: text\ndata: {"text": "partial"}\n\nevent: error\ndata: {"message": "The agent failed this turn."}\n\nevent: done\ndata: {}\n\n'
    with pytest.raises(AgentServerError):
        collect(runner_with(lambda request: sse_response(body)))


def test_a_non_200_answer_raises():
    with pytest.raises(AgentServerError):
        collect(runner_with(lambda request: httpx2.Response(500, text="boom")))


def test_an_unreachable_agent_raises():
    def handler(request):
        raise httpx2.ConnectError("refused", request=request)

    with pytest.raises(AgentServerError):
        collect(runner_with(handler))


def test_without_agent_url_the_demo_runner_is_used():
    assert isinstance(runner_from_env({}), DemoTurnRunner)


def test_with_agent_url_the_remote_runner_is_used():
    runner = runner_from_env({"AGENT_URL": "http://localhost:9000/"})
    assert isinstance(runner, RemoteTurnRunner)
    assert runner.base_url == "http://localhost:9000"


def test_the_capabilities_go_to_the_agent_in_the_body_and_are_left_out_when_there_are_none():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return sse_response(b"event: done\ndata: {}\n\n")

    caps = {"1.0": {"supportedCatalogIds": ["https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"]}}
    collect(runner_with(handler), renderer_capabilities=caps)
    collect(runner_with(handler))
    assert bodies[0]["renderer_capabilities"] == caps
    assert "renderer_capabilities" not in bodies[1]


def test_streamed_pieces_and_status_lines_are_passed_on_as_they_come():
    body = (
        b'event: status\ndata: {"text": "Looking up the customer\xe2\x80\xa6"}\n\n'
        b'event: text_delta\ndata: {"id": "m1", "text": "Hel"}\n\n'
        b'event: text_delta\ndata: {"id": "m1", "text": "lo"}\n\n'
        b'event: done\ndata: {}\n\n'
    )
    assert collect(runner_with(lambda request: sse_response(body))) == [
        StatusEvent("Looking up the customer\u2026"),
        TextDelta("m1", "Hel"),
        TextDelta("m1", "lo"),
    ]
