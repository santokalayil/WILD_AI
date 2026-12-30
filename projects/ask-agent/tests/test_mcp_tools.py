"""MCP tools in a bundle: only the allow-listed tools of a server, prefixed with the server's name."""

import asyncio
import logging
import socket
import time

import pytest

from ask_agent.bundle.loader import load_bundle
from ask_agent.bundle.mcp_tools import load_mcp_tools
from ask_agent.bundle.profile import BundleError, McpServerSpec
from ask_agent.progress import labels_of
from examples.mcp_server import create_app
from servers import running


@pytest.fixture(scope="module")
def url():
    with running(create_app()) as port:
        yield f"http://127.0.0.1:{port}/mcp"


def spec(url, tools=("shout",), **more) -> McpServerSpec:
    return McpServerSpec(name="demo", url=url, tools=list(tools), **more)


def load(*specs, env=None):
    return asyncio.run(load_mcp_tools(list(specs), env or {}))


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_an_allowed_tool_is_callable_and_prefixed(url):
    (tool,) = load(spec(url))
    assert tool.name == "demo_shout"
    assert tool.invoke({"text": "hi"}) == "HI"
    assert asyncio.run(tool.ainvoke({"text": "again"})) == "AGAIN"


def test_the_tool_keeps_the_servers_description_and_arguments(url):
    (tool,) = load(spec(url))
    assert "capital letters" in tool.description
    assert tool.args["text"]["type"] == "string"


def test_a_tool_outside_the_allow_list_is_not_offered(url):
    assert [t.name for t in load(spec(url, tools=["shout"]))] == ["demo_shout"]  # `slow` is on the server
    assert sorted(t.name for t in load(spec(url, tools=["shout", "slow"]))) == ["demo_shout", "demo_slow"]


def test_the_label_names_the_server_and_tool(url):
    tools = load(spec(url))
    assert labels_of(tools)["demo_shout"].text == "Calling demo MCP tool: shout"


def test_an_allowed_tool_the_server_lacks_is_an_error(url):
    with pytest.raises(BundleError) as error:
        load(spec(url, tools=["shout", "whisper"]))
    assert "demo" in str(error.value) and "whisper" in str(error.value)


def test_an_unreachable_server_stops_the_start_unless_optional(caplog):
    dead = f"http://127.0.0.1:{free_port()}/mcp"
    with pytest.raises(BundleError) as error:
        load(spec(dead))
    assert "demo" in str(error.value)
    assert "ExceptionGroup" not in str(error.value)  # the message names the real cause, not the wrapper
    with caplog.at_level(logging.WARNING, logger="ask_agent"):
        assert load(spec(dead, optional=True)) == []
    assert any("demo" in record.getMessage() for record in caplog.records)


def test_an_optional_server_that_lacks_a_tool_is_skipped_with_a_warning(url, caplog):
    with caplog.at_level(logging.WARNING, logger="ask_agent"):
        assert load(spec(url, tools=["whisper"], optional=True)) == []
    assert any("whisper" in record.getMessage() for record in caplog.records)


def test_a_slow_call_returns_error_text_inside_the_time_limit(url):
    (tool,) = load(spec(url, tools=["slow"], timeout_seconds=0.2))
    started = time.monotonic()
    text = asyncio.run(tool.ainvoke({"seconds": 5}))
    assert "timed out" in text
    assert time.monotonic() - started < 2


def test_a_server_that_goes_away_gives_error_text_not_an_exception():
    with running(create_app()) as port:
        (tool,) = load(spec(f"http://127.0.0.1:{port}/mcp"))
        assert tool.invoke({"text": "ok"}) == "OK"
    text = tool.invoke({"text": "again"})  # the server has stopped
    assert "could not be reached" in text and "demo_shout" in text


def test_a_missing_header_variable_is_named_but_its_value_never_is(url):
    with pytest.raises(BundleError) as error:
        load(spec(url, headers_env={"Authorization": "NO_SUCH_VAR"}), env={})
    assert "NO_SUCH_VAR" in str(error.value)


def test_a_header_variable_that_is_set_is_sent_and_not_logged(url, caplog):
    with caplog.at_level(logging.DEBUG, logger="ask_agent"):
        tools = load(spec(url, headers_env={"Authorization": "TOKEN_VAR"}), env={"TOKEN_VAR": "s3cret-value"})
    assert [t.name for t in tools] == ["demo_shout"]
    assert "s3cret-value" not in caplog.text


def test_the_loader_adds_mcp_tools_to_the_bundle(url, tmp_path):
    folder = tmp_path / "acme"
    folder.mkdir()
    (folder / "profile.toml").write_text(
        f'name = "Acme"\nmodel = "azure/x"\nfeatures = []\n'
        f'[[mcp_servers]]\nname = "demo"\nurl = "{url}"\ntools = ["shout"]\n'
    )
    bundle = load_bundle(folder)
    assert [t.name for t in bundle.tools] == ["demo_shout"]
    assert bundle.labels["demo_shout"].text == "Calling demo MCP tool: shout"


def test_the_demo_bundle_still_loads_with_nothing_listening_on_its_mcp_port():
    from conftest import SHIPPED_DEMO

    assert load_bundle(SHIPPED_DEMO).name == "SanAI"  # its mcp entry is optional


def test_an_mcp_tool_with_the_name_of_a_bundle_tool_is_an_error(url, tmp_path):
    folder = tmp_path / "acme"
    folder.mkdir()
    (folder / "profile.toml").write_text(
        f'name = "Acme"\nmodel = "azure/x"\nfeatures = []\n'
        f'[[mcp_servers]]\nname = "demo"\nurl = "{url}"\ntools = ["shout"]\n'
    )
    (folder / "tools.py").write_text(
        "from langchain.tools import tool\n\n@tool\ndef demo_shout(text: str) -> str:\n    \"\"\"Mine.\"\"\"\n    return text\n\nTOOLS = [demo_shout]\n"
    )
    with pytest.raises(BundleError) as error:
        load_bundle(folder)
    assert "demo_shout" in str(error.value)


def test_an_agent_turn_can_call_an_mcp_tool_and_the_status_line_reads_well(url, tmp_path):
    from langchain_core.messages import ToolMessage
    from ask_agent.port import StatusEvent
    from ask_agent.san_agent import SanAgent, build_agent
    from ask_agent.stream import status_for
    from support import call, spy

    folder = tmp_path / "acme"
    folder.mkdir()
    (folder / "profile.toml").write_text(
        f'name = "Acme"\nmodel = "azure/x"\nfeatures = []\n'
        f'[[mcp_servers]]\nname = "demo"\nurl = "{url}"\ntools = ["shout"]\n'
    )
    bundle = load_bundle(folder)
    graph = build_agent(spy(call("demo_shout", text="hello"), "It says HELLO."), bundle=bundle)
    agent = SanAgent(graph, user_name="Test User", bundle=bundle)

    async def go():
        return [e async for e in agent.run_turn("s1", "shout hello")]

    events = asyncio.run(go())
    assert StatusEvent(status_for("demo_shout", bundle.labels, None)) in events
    assert "Calling demo MCP tool: shout" in status_for("demo_shout", bundle.labels, None)
    state = asyncio.run(graph.aget_state({"configurable": {"thread_id": "s1"}}))
    results = [m.content for m in state.values["messages"] if isinstance(m, ToolMessage)]
    assert results == ["HELLO"]  # the tool really ran against the server
