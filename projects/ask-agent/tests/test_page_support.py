"""The agent only offers and describes what the page said it can draw."""

import asyncio
import json

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from ask_agent.context import SanContext
from ask_agent.page_support import SYSTEM_PROMPT, tier, system_prompt
from ask_agent.san_agent import build_agent

WIDGETS = {"show_chart", "show_table", "show_stats"}


class Spy(GenericFakeChatModel):
    """Plays back fixed replies; remembers the tools it was offered and the prompt it saw."""

    offered: list = []
    prompts: list = []

    def bind_tools(self, tools, **kwargs):
        self.offered.append(sorted(getattr(t, "name", None) or t["name"] for t in tools))
        return self

    def _generate(self, messages, *args, **kwargs):
        self.prompts.append(messages[0].text)
        return super()._generate(messages, *args, **kwargs)


def spy(*replies):
    return Spy(messages=iter(replies), offered=[], prompts=[])


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def ask(agent, catalogs, thread="t"):
    config = {"configurable": {"thread_id": thread}, "recursion_limit": 10}
    context = SanContext(user_name="Test User", catalogs=catalogs)
    messages = {"messages": [{"role": "user", "content": "hello"}]}
    return asyncio.run(agent.ainvoke(messages, config=config, context=context))


def paused_form(agent, thread="t"):
    state = asyncio.run(agent.aget_state({"configurable": {"thread_id": thread}}))
    return json.dumps(state.interrupts[0].value)


def test_what_the_page_can_draw_sets_the_tier():
    assert tier(None) == "all"  # nothing said: as before
    assert tier(["basic", "ask"]) == "all"
    assert tier(["basic"]) == "basic"
    assert tier(["ask"]) == "none"  # our widgets sit inside basic Card, Row and Column
    assert tier([]) == "none"
    assert tier(["https://other.example/catalog.json"]) == "none"


def test_the_full_prompt_is_the_one_the_agent_always_had():
    assert system_prompt("all") == SYSTEM_PROMPT
    assert "show_chart" in SYSTEM_PROMPT and "dropdown" in SYSTEM_PROMPT and "surface(" in SYSTEM_PROMPT


def test_the_basic_prompt_drops_the_widgets_and_the_dropdown_and_says_so():
    text = system_prompt("basic")
    assert "show_chart" not in text and "show_table" not in text and "dropdown" not in text
    assert "ask_user" in text and "surface(" in text
    assert "cannot draw" in text


def test_the_plain_prompt_drops_all_ui():
    text = system_prompt("none")
    assert "ask_user" not in text and "show_chart" not in text and "surface(" not in text
    assert "plain text" in text


def test_all_tools_are_offered_when_the_page_said_nothing_or_both_catalogs():
    for catalogs in (None, ["basic", "ask"]):
        model = spy(AIMessage(content="hi"))
        ask(build_agent(model), catalogs)
        assert WIDGETS | {"ask_user"} <= set(model.offered[0])


def test_the_widget_tools_are_hidden_when_only_the_basic_catalog_is_known():
    model = spy(AIMessage(content="hi"))
    ask(build_agent(model), ["basic"])
    assert not WIDGETS & set(model.offered[0])
    assert "ask_user" in model.offered[0] and "get_sales" in model.offered[0]


def test_the_form_tool_is_hidden_when_the_page_can_draw_nothing_we_know():
    model = spy(AIMessage(content="hi"))
    ask(build_agent(model), [])
    assert not (WIDGETS | {"ask_user"}) & set(model.offered[0])
    assert "get_sales" in model.offered[0]


def test_the_model_is_given_the_matching_prompt():
    for catalogs, tier_name in ((None, "all"), (["basic"], "basic"), ([], "none")):
        model = spy(AIMessage(content="hi"))
        ask(build_agent(model), catalogs)
        assert system_prompt(tier_name) in model.prompts[0]


def test_a_dropdown_becomes_a_text_box_when_the_page_has_no_select():
    field = {"name": "customer_name", "label": "Customer", "options": ["Sajan", "kunjumon"]}
    for catalogs, has_select in ((["basic", "ask"], True), (["basic"], False)):
        model = spy(call("ask_user", title="Who?", fields=[field]))
        agent = build_agent(model)
        ask(agent, catalogs)
        assert ("Select" in paused_form(agent)) is has_select


def test_the_tests_themselves_never_send_traces():
    import os

    assert os.environ["LANGSMITH_TRACING"] == "false"


def test_the_prompt_says_to_ask_when_the_item_is_not_named():
    for level in ("all", "basic"):
        text = system_prompt(level)
        assert "has not named" in text  # ask which one; do not pick from earlier turns or show everything
        assert "earlier messages" in text and "instead of asking" in text
    assert "has not named" not in system_prompt("none")  # no form tool there, so the rule is not given


def test_the_prompt_says_to_look_up_the_valid_values_before_asking():
    assert "call it first" in system_prompt("all")
    assert "call it first" not in system_prompt("basic")  # no dropdown there, so no reason to look them up
