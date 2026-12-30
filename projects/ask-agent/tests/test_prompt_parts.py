import asyncio

import pytest
from langchain_core.messages import AIMessage

from ask_agent.bundle.loader import load_bundle
from ask_agent.bundle.parts import PromptParts
from ask_agent.context import SanContext
from ask_agent.page_support import hidden_tools, system_prompt
from ask_agent.san_agent import build_agent
from ask_agent.widgets import EVERYTHING, WidgetConfig
from support import Spy, demo_bundle

LEVELS = ["all", "basic", "none"]


def parts(**changes) -> PromptParts:
    base = dict(persona="You are Acme Bot, a helpful assistant.\n\n", client_text="", widgets=frozenset(EVERYTHING), keeps_subagent_tool=False)
    return PromptParts(**{**base, **changes})


@pytest.mark.parametrize("level", LEVELS)
def test_the_shared_text_names_no_domain(level):
    text = system_prompt(level).lower()  # no parts given: the neutral default
    assert "customer" not in text and "sanai" not in text


def test_persona_then_rules_then_client_text():
    text = system_prompt("all", None, parts(client_text="ACME RULE\n"))
    assert text.startswith("You are Acme Bot, a helpful assistant.\n\n")
    assert text.index("Never use placeholders") < text.index("ACME RULE") < text.index("show_chart")


def test_a_feature_that_is_off_leaves_no_trace():
    without_charts = parts(widgets=frozenset(EVERYTHING - {"chart"}))
    assert "show_chart" not in system_prompt("all", None, without_charts)
    text = system_prompt("basic", None, without_charts)  # the page cannot draw tables either, so it is told so ...
    assert "tables or number cards" in text
    assert "charts" not in text  # ... but nothing is said about charts, which this bundle never had


def test_the_no_forms_note_only_when_ask_user_is_on():
    only_charts = WidgetConfig(allow=["chart"])  # forms not allowed here
    no_forms_feature = parts(widgets=frozenset({"chart", "table", "stats"}))
    assert "cannot ask with a form" not in system_prompt("all", only_charts, no_forms_feature)
    assert "cannot ask with a form" in system_prompt("all", only_charts, parts())


def test_a_bundle_with_nothing_on_still_gives_a_clean_prompt():
    bare = PromptParts(persona="You are Bare.\n\n", client_text="", widgets=frozenset(), keeps_subagent_tool=False)
    for level in ("all", "basic"):
        text = system_prompt(level, None, bare)
        assert text.startswith("You are Bare.\n\nWhen a tool needs")
        assert "\n\n\n" not in text and "show_" not in text and "ask_user" not in text


def test_the_task_tool_stays_visible_with_subagents():
    assert "task" not in hidden_tools(set(), True, frozenset({"task"}))
    assert "ls" in hidden_tools(set(), True, frozenset({"task"}))
    assert {"task", "ls"} <= hidden_tools(set(), True)


def offered_with_builtins_hidden(bundle):
    model = Spy(messages=iter([AIMessage(content="hi")]), offered=[], prompts=[])
    context = SanContext(user_name="x", widgets=WidgetConfig(hide_builtin_tools=True))
    config = {"configurable": {"thread_id": "t"}, "recursion_limit": 10}
    asyncio.run(build_agent(model, bundle=bundle).ainvoke({"messages": [{"role": "user", "content": "hi"}]}, config=config, context=context))
    return set(model.offered[0])


def test_build_agent_with_subagents_keeps_task_when_builtins_are_hidden(tmp_path):
    offered = offered_with_builtins_hidden(demo_bundle())  # the demo has a sub-agent
    assert "task" in offered and "ls" not in offered
    (tmp_path / "profile.toml").write_text('name = "Solo"\nmodel = "azure/x"\nfeatures = ["ask_user"]\n')
    offered = offered_with_builtins_hidden(load_bundle(tmp_path))  # no sub-agents: all the built-ins stay hidden
    assert offered == {"ask_user"}


@pytest.mark.parametrize("level", LEVELS)
def test_a_bundle_with_sub_agents_is_told_to_write_the_task_as_their_description_asks(level):
    with_subs = system_prompt(level, parts=parts(keeps_subagent_tool=True))
    assert "description" in with_subs and "sub-agent" in with_subs
    assert "sub-agent" not in system_prompt(level, parts=parts(keeps_subagent_tool=False))  # no cost for a bundle without them


def test_the_sub_agent_rule_names_no_domain():
    text = system_prompt("all", parts=parts(keeps_subagent_tool=True)).lower()
    assert "customer" not in text and "shout" not in text
