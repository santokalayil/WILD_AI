"""The agent only offers and describes what the page said it can draw."""

from langchain_core.messages import AIMessage
from support import SYSTEM_PROMPT, WIDGETS, ask, call, paused_form, spy, system_prompt

from ask_agent.page_support import system_prompt as shared_prompt
from ask_agent.page_support import tier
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
    assert "show_chart" in SYSTEM_PROMPT and "picks one instead of typing" in SYSTEM_PROMPT


def test_the_basic_prompt_drops_the_widget_tools_and_says_so():
    text = system_prompt("basic")
    assert "show_chart" not in text and "show_table" not in text and "show_stats" not in text
    assert "ask_user" in text and "list_customers" in text  # forms and choices still work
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
    assert "has not named" not in shared_prompt("none")  # no form tool there, so the shared rule is not given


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


def test_the_deep_agent_file_and_subagent_tools_are_offered_by_default():
    """Hiding them saves about a quarter of the prompt start, but in our runs the model then stopped asking which
    customer was meant and showed a table instead (forms in about 2 of 22 runs, against 18 of 24 with them visible)."""
    from ask_agent.page_support import UNUSED_BUILTINS

    assert WidgetConfig().hide_builtin_tools is False
    model = spy(AIMessage(content="hi"))
    ask(build_agent(model), None)
    assert {"ls", "read_file", "write_file", "edit_file", "glob", "grep", "task"} <= set(model.offered[0])
    assert {"ls", "read_file", "write_file", "edit_file", "glob", "grep", "task"} <= UNUSED_BUILTINS


def test_the_config_can_hide_the_file_and_subagent_tools_to_shrink_the_prompt_start():
    from ask_agent.page_support import UNUSED_BUILTINS

    hide = WidgetConfig(hide_builtin_tools=True)
    for catalogs in (None, ["basic", "ask"], ["basic"], []):
        model = spy(AIMessage(content="hi"))
        ask(build_agent(model), catalogs, widgets=hide)
        assert not (UNUSED_BUILTINS - {"task"}) & set(model.offered[0])
        assert "task" in model.offered[0]  # the demo bundle has a sub-agent, so the tool that calls it stays
        assert {"get_sales", "list_customers", "get_customer_details"} <= set(model.offered[0])


def test_every_tool_the_agent_really_has_is_still_offered_when_the_builtins_are_hidden():
    model = spy(AIMessage(content="hi"))
    ask(build_agent(model), None, widgets=WidgetConfig(hide_builtin_tools=True))
    assert {
        "agent_name", "user_name", "get_customer_details", "get_sales",
        "get_sales_summary", "list_customers", "ask_user", "task",  # task: the demo has a sub-agent
    } | WIDGETS == set(model.offered[0])


def test_the_prompt_tells_the_model_the_widgets_end_its_turn():
    full = system_prompt("all")
    assert "end your turn" in full and "same step" in full
    assert "end your turn" not in system_prompt("all", WidgetConfig(end_turn_after_widgets=False))
    assert "end your turn" not in system_prompt("basic")  # no widget tools there


# --- the A2UI writing guide is only sent when the model may write UI itself ---

FULL = WidgetConfig(a2ui_prompt="full")
LEAN = WidgetConfig(a2ui_prompt="lean")


def test_by_default_the_model_is_not_given_the_a2ui_writing_guide():
    """Forms, charts, tables and number cards are all drawn by code, so the guide (most of the prompt) is not needed."""
    assert WidgetConfig().a2ui_prompt == "off"
    for text in (SYSTEM_PROMPT, system_prompt("basic"), system_prompt("all")):
        assert "surface(" not in text and "Positional Component Signatures" not in text
    assert len(SYSTEM_PROMPT) < 4000


def test_the_full_guide_can_be_turned_back_on():
    for level in ("all", "basic"):
        text = system_prompt(level, FULL)
        assert "surface(" in text and "Positional Component Signatures" in text and "AudioPlayer" in text
    assert "surface(" not in system_prompt("none", FULL)  # a page that cannot draw anything never gets it


def test_the_lean_guide_keeps_the_rules_but_only_the_listed_components_and_functions():
    full, lean = system_prompt("all", FULL), system_prompt("all", LEAN)
    assert "surface(" in lean and "Card" in lean and "TextField" in lean
    signatures = lean.split("Positional Component Signatures")[1].split("Positional Function")[0]
    assert "Card" in signatures and "AudioPlayer" not in signatures and "DateTimeInput" not in signatures
    assert "Token Reference" in full and "Token Reference" not in lean  # the date-format docs go with formatDate
    assert len(lean) < len(full)


def test_the_lean_guide_follows_the_config_lists():
    small = system_prompt("all", WidgetConfig(a2ui_prompt="lean", a2ui_components=["Text", "Column"], a2ui_functions=["required"]))
    assert len(small) < len(system_prompt("all", LEAN))
    assert "Button" not in small.split("Positional Component Signatures")[1]


def test_the_guide_setting_is_checked_and_read_from_the_file(tmp_path):
    import pytest
    from pydantic import ValidationError

    from ask_agent.widgets import load_widget_config

    with pytest.raises(ValidationError):
        WidgetConfig(a2ui_prompt="sometimes")
    path = tmp_path / "w.toml"
    path.write_text('a2ui_prompt = "lean"\na2ui_components = ["Text"]\n')
    assert load_widget_config(path).a2ui_prompt == "lean"
    assert load_widget_config().a2ui_prompt == "off"  # the shipped default


def test_the_model_gets_the_guide_only_when_the_config_says_so():
    for config, expected in ((None, False), (FULL, True), (LEAN, True)):
        model = spy(AIMessage(content="hi"))
        ask(build_agent(model), None, widgets=config)
        assert ("surface(" in model.prompts[0]) is expected


# The model once typed a table by hand for percentages it had worked out from a tool's numbers: the table tool said "use
# only what a tool returned", so the worked-out rows did not seem to qualify.
def test_the_model_is_told_not_to_type_a_table_when_the_page_can_draw_one():
    text = system_prompt("all")
    assert "Do not write a table in markdown" in text
    assert "worked out from what a tool returned" in text


def test_a_page_that_cannot_draw_tables_is_not_told_that_and_may_get_a_markdown_table():
    text = system_prompt("basic")
    assert "Do not write a table in markdown" not in text
    assert "a markdown table" in text  # the fallback for a page that cannot draw one


def test_the_table_tool_accepts_rows_worked_out_from_a_tools_data():
    from ask_agent.ask_widgets import show_table

    assert "worked out from what a tool returned" in show_table.description
    assert "never invent" in show_table.description.lower()


# The model once drew a story's graph as ASCII art in a code block: the chart rule said "never invent numbers", so a chart
# of made-up story values seemed forbidden. With the chart widget available it must use it; without it, text is fine.
def test_the_model_is_told_to_use_the_chart_widget_and_never_draw_a_chart_as_text():
    text = system_prompt("all")
    assert "Do not draw a chart or diagram as text" in text
    assert "ASCII" in text


def test_an_illustrative_chart_may_use_made_up_values_if_the_title_says_so():
    text = system_prompt("all")
    assert "illustrative or made-up chart" in text
    assert "example data" in text


def test_real_data_still_has_to_come_from_a_tool_and_is_never_invented():
    text = system_prompt("all")
    assert "Real data must come from a tool first" in text
    assert "never invent it" in text


def test_a_page_that_cannot_draw_charts_is_not_told_to_avoid_text_charts():
    text = system_prompt("basic")
    assert "Do not draw a chart or diagram as text" not in text
    assert "cannot draw charts" in text  # plain text is the fallback there


def test_the_chart_tool_says_the_same_about_real_and_made_up_values():
    from ask_agent.ask_chart import show_chart

    doc = show_chart.description
    assert "never invent real numbers" in doc.lower()
    assert "example data" in doc
    assert "as text" in doc


# The general rule: when a widget that fits is available, use it and do not imitate it in text. It names only what the page
# can draw, so it never contradicts the "write it as text" fallback for a page that cannot.
def test_the_model_is_told_to_use_any_widget_that_fits_instead_of_imitating_it():
    text = system_prompt("all")
    assert "instead of imitating it in text" in text
    for imitation in ("ASCII art", "markdown tables", "lists of headline numbers", "hand-written forms"):
        assert imitation in text


def test_the_general_rule_names_only_what_the_page_can_draw():
    text = system_prompt("basic")  # forms work, charts, tables and number cards do not
    assert "instead of imitating it in text" in text and "hand-written forms" in text
    assert "ASCII art" not in text and "markdown tables" not in text and "lists of headline numbers" not in text


def test_a_bundle_with_only_number_cards_is_told_only_about_those():
    from ask_agent.bundle.parts import PromptParts

    parts = PromptParts(persona="P\n\n", client_text="", widgets=frozenset({"stats"}), keeps_subagent_tool=False)
    text = shared_prompt("all", None, parts)
    assert "lists of headline numbers" in text
    assert "ASCII art" not in text and "markdown tables" not in text and "hand-written forms" not in text


def test_a_page_that_draws_nothing_gets_no_general_rule():
    assert "instead of imitating it in text" not in system_prompt("none")


def test_tables_and_number_cards_may_also_show_example_values_when_asked():
    text = system_prompt("all")
    assert "Get real data from a tool first" in text
    assert "as an example" in text and "example data" in text


def test_the_number_card_tool_says_the_same_about_real_and_made_up_values():
    from ask_agent.ask_widgets import show_stats

    doc = show_stats.description
    assert "never invent real numbers" in doc.lower()
    assert "example data" in doc
