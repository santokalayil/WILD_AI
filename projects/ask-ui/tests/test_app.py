import httpx2
from fastapi.testclient import TestClient

from ask_ui.ag_ui_proxy import AgUiProxy
from ask_ui.app import create_app


def relay():
    proxy = AgUiProxy("http://agent.test/", transport=httpx2.MockTransport(lambda request: httpx2.Response(200, content=b"")))
    return proxy


def test_serves_the_built_frontend_after_the_api_route(tmp_path):
    (tmp_path / "index.html").write_text("<h1>ask-ui</h1>")
    client = TestClient(create_app(relay(), frontend_dir=tmp_path))
    assert "<h1>ask-ui</h1>" in client.get("/").text
    assert client.post("/api/ag-ui", content=b"{}").status_code == 200  # the route wins over the page's fallback


def test_without_a_frontend_build_the_root_is_not_found():
    assert TestClient(create_app(relay())).get("/").status_code == 404


def test_the_old_stream_route_is_gone():
    assert TestClient(create_app(relay())).post("/api/agent", json={"session_id": "s", "text": "hi"}).status_code == 404
