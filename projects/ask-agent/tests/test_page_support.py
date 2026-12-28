"""The agent only offers and describes what the page said it can draw."""

from langchain_core.messages import AIMessage
from support import WIDGETS, ask, call, paused_form, spy

from ask_agent.page_support import SYSTEM_PROMPT, system_prompt, tier
from ask_agent.san_agent import build_agent
from ask_agent.widgets import WidgetConfig


def test_what_the_page_can_draw_sets_the_tier():
    assert tier(None) == "all"  # nothing said: as before
    assert tier(["basic", "ask"]) == "all"
    assert tier(["basic"]) == "basic"
    assert tier(["ask"]) == "none"  # our widgets sit inside basic Card, Row and Column
    assert tier([]) == "none"
    assert tier(["https://other.example/catalog.json"]) == "none"


def test_the_full_prompt_is_the_one_the_agent_always_had():
    assert system_prompt("all") == SYSTEM_PROMPT
    assert "show_chart" in SYSTEM_PROMPT and "picks one instead of typing" in SYSTEM_PROMPT and "surface(" in SYSTEM_PROMPT


def test_the_basic_prompt_drops_the_widget_tools_and_says_so():
    text = system_prompt("basic")
    assert "show_chart" not in text and "show_table" not in text and "show_stats" not in text
    assert "ask_user" in text and "surface(" in text and "list_customers" in text  # forms and choices still work
    assert "cannot draw charts, tables or number cards" in text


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
    assert "call it first" in system_prompt("all") and "call it first" in system_prompt("basic")
    assert "call it first" not in system_prompt("none")


def test_the_config_can_hide_tools_even_when_the_page_can_draw_everything():
    only_tables = WidgetConfig(allow=["text", "table"])
    model = spy(AIMessage(content="hi"))
    ask(build_agent(model), ["basic", "ask"], widgets=only_tables)
    offered = set(model.offered[0])
    assert "show_table" in offered and "ask_user" in offered
    assert not {"show_chart", "show_stats"} & offered
    prompt = model.prompts[0]
    assert "show_table" in prompt and "show_chart" not in prompt and "show_stats" not in prompt
    assert "cannot draw charts or number cards" in prompt


def test_a_config_without_text_hides_the_form_tool_and_tells_the_model_to_ask_in_words():
    no_forms = WidgetConfig(allow=["chart", "table", "stats", "buttons"])
    model = spy(AIMessage(content="hi"))
    ask(build_agent(model), ["basic", "ask"], widgets=no_forms)
    assert "ask_user" not in model.offered[0] and "show_chart" in model.offered[0]
    assert "ask for it in words" in model.prompts[0]


def test_the_default_config_changes_nothing_for_a_full_page():
    model = spy(AIMessage(content="hi"))
    ask(build_agent(model), ["basic", "ask"])
    assert SYSTEM_PROMPT in model.prompts[0]
    assert WIDGETS | {"ask_user"} <= set(model.offered[0])
