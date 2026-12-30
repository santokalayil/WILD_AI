"""Remote A2A agents as sub-agents in a bundle. The example agent runs on a free localhost port; no internet."""

import asyncio
import logging
import socket
import time
from contextlib import contextmanager

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from ask_agent.bundle.a2a_agent import build_a2a_subagents
from ask_agent.bundle.loader import load_bundle
from ask_agent.bundle.profile import A2aSubAgentSpec, BundleError
from ask_agent.port import StatusEvent
from ask_agent.san_agent import SanAgent, build_agent
from ask_agent.stream import status_for
from examples.a2a_agent import create_app
from servers import running
from support import call, spy


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def agent(behavior="shout"):
    """The example agent, served; yields its base url."""
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    with running(create_app(url, behavior), port):
        yield url


def spec(url, **more) -> A2aSubAgentSpec:
    return A2aSubAgentSpec(kind="a2a", name="shouter", description="Repeats a message in capital letters.", url=url, **more)


def build(*specs, env=None):
    return asyncio.run(build_a2a_subagents(list(specs), env or {}))


def reply(sub, task="hello") -> str:
    """What the main agent would read: the last message the sub-agent returns for this task."""
    return sub["runnable"].invoke({"messages": [HumanMessage(task)]})["messages"][-1].text


def test_a_sub_agent_returns_the_remote_text():
    with agent() as url:
        (sub,) = build(spec(url))
        assert sub["name"] == "shouter" and sub["description"].startswith("Repeats")
        assert "HELLO" in reply(sub)
        assert "BONJOUR" in asyncio.run(sub["runnable"].ainvoke({"messages": [HumanMessage("bonjour")]}))["messages"][-1].text


def test_the_task_text_is_the_last_human_message():
    with agent() as url:
        (sub,) = build(spec(url))
        state = {"messages": [HumanMessage("first"), AIMessage("ok"), HumanMessage("second")]}
        assert reply_of(sub, state) == "SECOND"


def reply_of(sub, state) -> str:
    return sub["runnable"].invoke(state)["messages"][-1].text.strip()


def test_an_unreachable_card_stops_the_start_unless_optional(caplog):
    dead = f"http://127.0.0.1:{free_port()}"
    with pytest.raises(BundleError) as error:
        build(spec(dead))
    assert "shouter" in str(error.value) and "ExceptionGroup" not in str(error.value)
    with caplog.at_level(logging.WARNING, logger="ask_agent"):
        assert build(spec(dead, optional=True)) == []
    assert any("shouter" in record.getMessage() for record in caplog.records)


def test_an_empty_reply_becomes_error_text():
    with agent("silent") as url:
        (sub,) = build(spec(url))
        assert reply(sub).startswith("The remote agent")


def test_a_failed_task_becomes_error_text_with_its_reason():
    with agent("fail") as url:
        (sub,) = build(spec(url))
        text = reply(sub)
        assert text.startswith("The remote agent") and "the agent broke" in text


def test_an_agent_that_asks_for_more_input_is_returned_as_its_text():
    with agent("ask") as url:
        (sub,) = build(spec(url))
        assert "Which city?" in reply(sub)


def test_a_slow_agent_times_out_with_error_text():
    with agent("slow") as url:
        (sub,) = build(spec(url, timeout_seconds=0.5))
        started = time.monotonic()
        text = reply(sub)
        assert text.startswith("The remote agent") and "timed out" in text
        assert time.monotonic() - started < 3


def test_an_agent_that_goes_away_gives_error_text_not_an_exception():
    with agent() as url:
        (sub,) = build(spec(url))
        assert "HELLO" in reply(sub)
    assert reply(sub).startswith("The remote agent")  # the server has stopped


def test_a_missing_header_variable_is_named_but_its_value_never_is():
    with agent() as url:
        with pytest.raises(BundleError) as error:
            build(spec(url, headers_env={"Authorization": "NO_SUCH_VAR"}), env={})
        assert "NO_SUCH_VAR" in str(error.value)


def test_a_header_variable_that_is_set_is_accepted_and_not_logged(caplog):
    with agent() as url, caplog.at_level(logging.DEBUG, logger="ask_agent"):
        (sub,) = build(spec(url, headers_env={"Authorization": "TOKEN_VAR"}), env={"TOKEN_VAR": "s3cret-value"})
        assert "HELLO" in reply(sub)
    assert "s3cret-value" not in caplog.text


def make_bundle(folder, url, extra=""):
    folder.mkdir()
    (folder / "profile.toml").write_text(
        'name = "Acme"\nmodel = "azure/x"\nfeatures = []\n' + extra +
        f'[[subagents]]\nkind = "a2a"\nname = "shouter"\ndescription = "Repeats a message in capital letters."\nurl = "{url}"\n'
    )
    return folder


def test_the_loader_adds_a2a_subagents_next_to_local_ones(tmp_path):
    with agent() as url:
        folder = make_bundle(tmp_path / "acme", url)
        (folder / "local.md").write_text("You help.")
        with (folder / "profile.toml").open("a") as profile:
            profile.write('[[subagents]]\nkind = "local"\nname = "helper"\ndescription = "Helps."\nprompt = "local.md"\n')
        bundle = load_bundle(folder)
        assert sorted(sub["name"] for sub in bundle.subagents) == ["helper", "shouter"]


def test_an_a2a_subagent_keeps_the_task_tool_visible(tmp_path):
    with agent() as url:
        bundle = load_bundle(make_bundle(tmp_path / "acme", url))
        assert bundle.prompt_parts.keeps_subagent_tool


def test_the_demo_bundle_still_loads_with_nothing_listening_on_its_a2a_port():
    from conftest import SHIPPED_DEMO

    assert load_bundle(SHIPPED_DEMO).name == "SanAI"  # its a2a entry is optional


def test_the_status_line_for_a_sub_agent_names_it_and_the_agent_gets_the_remote_answer(tmp_path):
    with agent() as url:
        bundle = load_bundle(make_bundle(tmp_path / "acme", url))
        graph = build_agent(spy(call("task", description="say hello", subagent_type="shouter"), "It says hello."), bundle=bundle)
        turn = SanAgent(graph, user_name="Test User", bundle=bundle)

        async def go():
            return [event async for event in turn.run_turn("s1", "ask the shouter")]

        events = asyncio.run(go())
        line = status_for("task", bundle.labels, "shouter")
        assert StatusEvent(line) in events
        assert "shouter" in line and "task" not in line  # readable, not the raw tool id
        state = asyncio.run(graph.aget_state({"configurable": {"thread_id": "s1"}}))
        results = [m.content for m in state.values["messages"] if isinstance(m, ToolMessage)]
        assert results == ["SAY HELLO"]
