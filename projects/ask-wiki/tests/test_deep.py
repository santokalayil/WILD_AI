"""Run the real Deep Agents graph with a scripted model: no API calls."""

import asyncio

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from ask_wiki.deep import DeepAgentsWikiAgent
from ask_wiki.port import WikiAgent


class ScriptedModel(GenericFakeChatModel):
    """Plays back fixed replies and remembers which tools it was offered."""

    offered: list = []

    def bind_tools(self, tools, **kwargs):
        self.offered.append(sorted(getattr(t, "name", None) or t["name"] for t in tools))
        return self


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


@pytest.fixture
def wiki(tmp_path):
    root = tmp_path / "wiki"
    root.mkdir()
    (root / "index.md").write_text("# Index\n" + "word " * 100_000)
    (tmp_path / "secret.txt").write_text("TOPSECRET\n")
    (root / "link.md").symlink_to(tmp_path / "secret.txt")
    return root


def run(wiki, *replies, max_turns=10):
    model = ScriptedModel(messages=iter(replies), offered=[])
    agent = DeepAgentsWikiAgent(wiki_dir=wiki, model=model, max_turns=max_turns)
    return asyncio.run(agent.ask("q")), model, agent


def tool_outputs(agent):
    return " ".join(str(m.content) for m in agent.last_messages if m.type == "tool")


def snapshot(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*"))


def test_is_a_wiki_agent(wiki):
    assert issubclass(DeepAgentsWikiAgent, WikiAgent)


def test_answers_and_reports_sources(wiki):
    answer, model, _ = run(
        wiki, call("read_file", file_path="/index.md"), AIMessage(content="done")
    )
    assert (answer.text, answer.sources, answer.turns) == ("done", ["index.md"], 2)
    assert model.offered[0] == ["glob", "grep", "ls", "read_file"]


@pytest.mark.parametrize(
    "tool_call",
    [
        call("write_file", file_path="/new.md", content="x"),
        call("edit_file", file_path="/index.md", old_string="# Index", new_string="x"),
        call("delete", file_path="/index.md"),
        call("execute", command="ls"),
        call("task", description="x", subagent_type="general-purpose"),
    ],
)
def test_blocks_other_tools(wiki, tool_call):
    before = snapshot(wiki), (wiki / "index.md").read_text()
    _, _, agent = run(wiki, tool_call, AIMessage(content="done"))
    assert "not allowed" in tool_outputs(agent)
    assert (snapshot(wiki), (wiki / "index.md").read_text()) == before


@pytest.mark.parametrize("path", ["/../secret.txt", "/link.md"])
def test_cannot_read_outside_wiki(wiki, path):
    answer, _, agent = run(
        wiki, call("read_file", file_path=path), AIMessage(content="done")
    )
    assert "TOPSECRET" not in tool_outputs(agent)
    assert answer.sources == []


def test_large_results_are_not_saved_into_the_wiki(wiki):
    before = snapshot(wiki)
    run(wiki, call("grep", pattern="word", output_mode="content"), AIMessage(content="ok"))
    assert snapshot(wiki) == before


def test_stops_at_max_turns(wiki):
    with pytest.raises(RuntimeError, match="max_turns"):
        run(wiki, call("ls", path="/"), call("ls", path="/"), max_turns=1)


def test_ollama_models_get_a_bigger_context(wiki):
    local = DeepAgentsWikiAgent(wiki_dir=wiki, model="ollama_chat/some-model")
    hosted = DeepAgentsWikiAgent(wiki_dir=wiki, model="openai/some-model")
    assert local.model.model_kwargs == {"num_ctx": 16384}
    assert hosted.model.model_kwargs == {}


def test_runs_are_tagged_with_the_wiki_and_adapter(wiki):
    agent = DeepAgentsWikiAgent(wiki_dir=wiki, model=ScriptedModel(messages=iter([])))
    config = agent._run_config()
    assert config["run_name"] == "ask-wiki"
    assert config["tags"] == ["ask-wiki", "deepagents"]
    assert config["metadata"] == {"wiki": wiki.parent.name, "max_turns": 10}


def test_model_replies_serialize_without_warnings():
    """LangChain's tracer dumps every reply. LiteLLM's usage object used to trip it."""
    import warnings

    from langchain_core.messages import HumanMessage

    from ask_wiki.deep import _litellm

    model = _litellm("azure/some-deployment")
    model.model_kwargs = {"mock_response": "hello"}  # LiteLLM's no-network mode
    result = model.generate([[HumanMessage(content="hi")]])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result.model_dump()
    assert [str(w.message) for w in caught] == []
    usage = result.generations[0][0].message.response_metadata["token_usage"]
    assert isinstance(usage, dict) and "total_tokens" in usage


def test_caller_metadata_is_added_to_the_run_config(wiki):
    agent = DeepAgentsWikiAgent(wiki_dir=wiki, model=ScriptedModel(messages=iter([])))
    given = {"thread_id": "sess-1", "a2a_task_id": "task-1"}
    config = agent._run_config(given)
    assert config["metadata"] == {
        "wiki": wiki.parent.name,
        "max_turns": 10,
        "thread_id": "sess-1",
        "a2a_task_id": "task-1",
    }
    assert given == {"thread_id": "sess-1", "a2a_task_id": "task-1"}  # not changed


def test_metadata_reaches_the_trace_on_every_run(wiki):
    """thread_id must be on the model-call runs too, or LangSmith drops them from the thread."""
    from langchain_core.tracers.context import collect_runs

    agent = DeepAgentsWikiAgent(
        wiki_dir=wiki,
        model=ScriptedModel(messages=iter([AIMessage(content="done")])),
    )
    with collect_runs() as collector:
        asyncio.run(agent.ask("q", metadata={"thread_id": "sess-1", "a2a_task_id": "task-1"}))

    runs = collector.traced_runs
    assert {run.run_type for run in runs} >= {"chain", "llm"}  # the question and its model call
    for run in runs:
        assert run.extra["metadata"].get("thread_id") == "sess-1", run.name
        assert run.extra["metadata"].get("a2a_task_id") == "task-1", run.name
