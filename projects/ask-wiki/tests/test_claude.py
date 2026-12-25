"""Tests for the parts that need no model call."""

import asyncio

import pytest

from ask_wiki.claude import ClaudeWikiAgent
from ask_wiki.port import WikiAgent


@pytest.fixture
def wiki(tmp_path):
    root = tmp_path / "wiki"
    (root / "topic").mkdir(parents=True)
    (root / "index.md").write_text("# Index\n")
    (root / "topic" / "page.md").write_text("# Page\n")
    (tmp_path / "secret.txt").write_text("fake\n")
    return root


def decide(agent, tool, **tool_input):
    """Return "allow" or "deny" for one tool call."""
    event = {"tool_name": tool, "tool_input": tool_input}
    result = asyncio.run(agent._guard(event, "id", {"signal": None}))
    return result.get("hookSpecificOutput", {}).get("permissionDecision", "allow")


def test_rejects_folder_without_index(tmp_path):
    with pytest.raises(ValueError, match="index.md"):
        ClaudeWikiAgent(wiki_dir=tmp_path)


@pytest.mark.parametrize(
    "tool, tool_input",
    [
        ("Read", {"file_path": "index.md"}),
        ("Read", {"file_path": "topic/page.md"}),
        ("Grep", {"pattern": "Page"}),
        ("Glob", {"pattern": "**/*.md"}),
    ],
)
def test_allows_reading_inside_wiki(wiki, tool, tool_input):
    assert decide(ClaudeWikiAgent(wiki_dir=wiki), tool, **tool_input) == "allow"


@pytest.mark.parametrize(
    "tool, tool_input",
    [
        ("Read", {"file_path": "../secret.txt"}),
        ("Read", {"file_path": "/etc/hosts"}),
        ("Read", {}),
        ("Grep", {"pattern": "x", "path": ".."}),
        ("Glob", {"pattern": "../*"}),
        ("Glob", {"pattern": "/etc/*"}),
        ("Bash", {"command": "ls"}),
        ("Write", {"file_path": "index.md"}),
    ],
)
def test_denies_everything_else(wiki, tool, tool_input):
    assert decide(ClaudeWikiAgent(wiki_dir=wiki), tool, **tool_input) == "deny"


def test_denies_symlink_that_leaves_wiki(wiki):
    (wiki / "link.md").symlink_to(wiki.parent / "secret.txt")
    assert decide(ClaudeWikiAgent(wiki_dir=wiki), "Read", file_path="link.md") == "deny"


def test_options_are_locked_down(wiki):
    options = ClaudeWikiAgent(wiki_dir=wiki, max_turns=4)._options(set())
    assert options.tools == ["Read", "Grep", "Glob"]
    assert options.setting_sources == []
    assert options.strict_mcp_config is True
    assert options.max_turns == 4


def test_adapter_inherits_the_port(wiki):
    assert isinstance(ClaudeWikiAgent(wiki_dir=wiki), WikiAgent)


def test_port_cannot_be_used_without_ask():
    class Incomplete(WikiAgent):
        pass

    with pytest.raises(TypeError):
        Incomplete()


def test_every_adapter_accepts_metadata():
    """The port lets callers pass trace labels. The Claude adapter is not traced and ignores them."""
    import inspect

    from ask_wiki.deep import DeepAgentsWikiAgent

    for cls in (WikiAgent, ClaudeWikiAgent, DeepAgentsWikiAgent):
        assert "metadata" in inspect.signature(cls.ask).parameters, cls.__name__
