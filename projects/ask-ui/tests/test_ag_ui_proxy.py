"""POST /api/ag-ui: a plain pass-through to the agent server's POST /ag-ui. The relay adds nothing and keeps nothing."""

import httpx2
from fastapi.testclient import TestClient

from ask_ui.ag_ui_proxy import AgUiProxy
from ask_ui.app import create_app
from ask_ui.config import ag_ui_proxy_from_env

EVENTS = b'data: {"type":"RUN_STARTED","threadId":"t","runId":"r"}\n\ndata: {"type":"RUN_FINISHED","threadId":"t","runId":"r"}\n\n'


def client_for(handler):
    proxy = AgUiProxy("http://agent.test/", transport=httpx2.MockTransport(handler))
    return TestClient(create_app(proxy))


def test_the_body_goes_to_the_agents_ag_ui_route_unchanged_and_the_events_come_back():
    seen = []

    def handler(request):
        seen.append((request.method, str(request.url), request.content, request.headers.get("content-type")))
        return httpx2.Response(200, content=EVENTS, headers={"content-type": "text/event-stream"})

    body = b'{"threadId":"t","runId":"r","messages":[],"tools":[],"context":[],"state":{},"forwardedProps":{}}'
    response = client_for(handler).post("/api/ag-ui", content=body, headers={"content-type": "application/json"})
    assert seen == [("POST", "http://agent.test/ag-ui", body, "application/json")]
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/event-stream")
    assert response.content == EVENTS


def test_the_accept_header_is_passed_on_because_the_agent_picks_the_encoding_from_it():
    seen = []

    def handler(request):
        seen.append(request.headers.get("accept"))
        return httpx2.Response(200, content=EVENTS, headers={"content-type": "text/event-stream"})

    client_for(handler).post("/api/ag-ui", content=b"{}", headers={"content-type": "application/json", "accept": "text/event-stream"})
    assert seen == ["text/event-stream"]


def test_nothing_else_the_browser_sent_is_forwarded():
    seen = []

    def handler(request):
        seen.append(dict(request.headers))
        return httpx2.Response(200, content=EVENTS, headers={"content-type": "text/event-stream"})

    client_for(handler).post(
        "/api/ag-ui", content=b"{}", headers={"content-type": "application/json", "cookie": "a=b", "authorization": "Bearer x"}
    )
    assert "cookie" not in seen[0] and "authorization" not in seen[0]


def test_events_that_arrive_in_several_chunks_come_back_whole():
    async def chunks():
        yield EVENTS[:40]
        yield EVENTS[40:]

    def handler(request):
        return httpx2.Response(200, content=chunks(), headers={"content-type": "text/event-stream"})

    assert client_for(handler).post("/api/ag-ui", content=b"{}", headers={"content-type": "application/json"}).content == EVENTS


def test_an_answer_that_is_not_200_comes_back_with_its_status_and_body():
    def handler(request):
        return httpx2.Response(422, json={"detail": "The run input has no user message and no resume."})

    response = client_for(handler).post("/api/ag-ui", content=b"{}", headers={"content-type": "application/json"})
    assert response.status_code == 422
    assert response.json() == {"detail": "The run input has no user message and no resume."}


def test_an_agent_that_cannot_be_reached_is_a_502_with_a_fixed_sentence():
    def handler(request):
        raise httpx2.ConnectError("refused: secret detail", request=request)

    response = client_for(handler).post("/api/ag-ui", content=b"{}", headers={"content-type": "application/json"})
    assert response.status_code == 502
    assert response.json() == {"detail": "Could not reach the agent server."}
    assert "secret" not in response.text


def test_the_proxy_comes_from_agent_url_and_defaults_to_where_ask_agent_normally_runs():
    proxy = ag_ui_proxy_from_env({"AGENT_URL": "http://agent.example:9000/"})
    assert isinstance(proxy, AgUiProxy) and proxy.base_url == "http://agent.example:9000"
    assert ag_ui_proxy_from_env({}).base_url == "http://localhost:9000"
    assert ag_ui_proxy_from_env({"AGENT_URL": "  "}).base_url == "http://localhost:9000"


REASONING = (
    b'data: {"type":"REASONING_START","messageId":"r1"}\n\n'
    b'data: {"type":"REASONING_MESSAGE_START","messageId":"r1","role":"reasoning"}\n\n'
    b'data: {"type":"REASONING_MESSAGE_CONTENT","messageId":"r1","delta":"Compare the months."}\n\n'
    b'data: {"type":"REASONING_MESSAGE_END","messageId":"r1"}\n\n'
    b'data: {"type":"REASONING_END","messageId":"r1"}\n\n'
)


def test_reasoning_events_pass_through_untouched_like_any_other_event():
    def handler(request):
        return httpx2.Response(200, content=EVENTS + REASONING, headers={"content-type": "text/event-stream"})

    response = client_for(handler).post("/api/ag-ui", content=b"{}", headers={"content-type": "application/json"})
    assert response.content == EVENTS + REASONING
