"""ask_user picks each field's widget from the page, the config and the data."""

import asyncio
import json

import pytest
from langgraph.types import Command
from langchain_core.messages import AIMessage
from pydantic import ValidationError

from support import ask, call, paused_form, spy

from ask_agent.ask_form import Field
from ask_agent.ask_user import answer_model
from ask_agent.san_agent import build_agent
from ask_agent.context import SanContext
from ask_agent.widgets import WidgetConfig

FEW = {"name": "customer_name", "label": "Customer", "options": ["Sajan", "kunjumon"]}
MANY = {"name": "customer_name", "label": "Customer", "options": ["a", "b", "c", "d", "e"]}
TWO_FIELDS = [FEW, {"name": "city", "label": "City"}]
BOTH = ["basic", "ask"]


def form_for(fields, catalogs, config=None):
    model = spy(call("ask_user", title="Who?", fields=fields))
    agent = build_agent(model)
    ask(agent, catalogs, widgets=config)
    return paused_form(agent)


def test_a_few_short_options_are_buttons_on_a_page_that_has_everything():
    text = form_for([FEW], BOTH)
    assert '"option_0"' in text and "Select" not in text and "ChoicePicker" not in text


def test_many_options_are_a_dropdown_when_the_page_has_one():
    text = form_for([MANY], BOTH)
    assert "Select" in text and '"option_0"' not in text


def test_many_options_are_chips_on_a_page_with_only_the_basic_catalog():
    text = form_for([MANY], ["basic"])
    assert "ChoicePicker" in text and "chips" in text and "Select" not in text


def test_a_few_options_are_buttons_on_a_basic_page_too():
    assert '"option_0"' in form_for([FEW], ["basic"])


def test_a_form_with_two_fields_never_uses_buttons():
    text = form_for(TWO_FIELDS, BOTH)
    assert "Select" in text and '"option_0"' not in text and "other_field" not in text


def test_every_one_field_choice_has_an_other_box_unless_the_config_turns_it_off():
    assert "other_field" in form_for([FEW], BOTH)
    assert "other_field" not in form_for([FEW], BOTH, WidgetConfig(allow_other=False))


def test_the_config_can_remove_a_widget_and_the_choice_falls_back():
    no_buttons = WidgetConfig(allow=["text", "dropdown", "chips"])
    assert "Select" in form_for([FEW], BOTH, no_buttons)
    text_only = WidgetConfig(allow=["text"])
    text = form_for([FEW], BOTH, text_only)
    assert "TextField" in text and "Select" not in text and "ChoicePicker" not in text and "other_field" not in text


def test_a_chip_answer_is_a_list_of_one_and_becomes_a_plain_string():
    fields = [Field(**MANY)]
    model = answer_model(fields, {"customer_name": "chips"}, other=False)
    assert model.model_validate({"customer_name": ["a"]}).model_dump() == {"customer_name": "a"}
    for bad in (["a", "b"], [], ["zzz"], "zzz"):
        with pytest.raises(ValidationError):
            model.model_validate({"customer_name": bad})


def test_with_an_other_box_any_typed_answer_is_accepted_and_without_it_only_the_options():
    fields = [Field(**FEW)]
    free = answer_model(fields, {"customer_name": "buttons"}, other=True)
    assert free.model_validate({"customer_name": "Someone else"}).model_dump() == {"customer_name": "Someone else"}
    strict = answer_model(fields, {"customer_name": "buttons"}, other=False)
    with pytest.raises(ValidationError):
        strict.model_validate({"customer_name": "Someone else"})
    with pytest.raises(ValidationError):
        free.model_validate({"customer_name": "   "})


def test_a_text_box_for_a_field_that_had_options_accepts_what_was_typed():
    model = answer_model([Field(**FEW)], {"customer_name": "text"}, other=False)
    assert model.model_validate({"customer_name": "Someone"}).model_dump() == {"customer_name": "Someone"}


def test_the_answer_comes_back_to_the_model_as_json():
    model = spy(call("ask_user", title="Who?", fields=[FEW]), AIMessage(content="done"))
    agent = build_agent(model)
    ask(agent, BOTH)
    config = {"configurable": {"thread_id": "t"}, "recursion_limit": 10}
    context = SanContext(user_name="x", catalogs=BOTH)
    result = asyncio.run(agent.ainvoke(Command(resume={"customer_name": "Sajan"}), config=config, context=context))
    tool = [m for m in result["messages"] if m.type == "tool"][-1]
    assert json.loads(tool.content) == {"customer_name": "Sajan"}


SUGGESTIONS_ON = WidgetConfig(allow_style_hint=True)


def test_the_model_can_suggest_a_style_when_the_config_allows_it_and_code_checks_it():
    chips = {**MANY, "style": "chips"}
    assert "ChoicePicker" in form_for([chips], BOTH, SUGGESTIONS_ON)  # a fitting suggestion is used
    too_many_for_buttons = {**MANY, "style": "buttons"}
    text = form_for([too_many_for_buttons], BOTH, SUGGESTIONS_ON)
    assert "Select" in text and '"option_0"' not in text  # an unfitting one is ignored


def test_by_default_the_suggestion_is_ignored_so_the_automatic_rule_always_decides():
    dropdown_for_two = {**FEW, "style": "dropdown"}
    text = form_for([dropdown_for_two], BOTH)
    assert '"option_0"' in text and "Select" not in text  # two short options stay buttons


def test_the_style_field_is_optional_and_only_allows_the_three_choice_styles():
    assert Field(**FEW).style is None
    with pytest.raises(ValidationError):
        Field(**FEW, style="carousel")
    assert "style" not in Field.model_json_schema().get("required", [])


def test_the_style_hint_is_described_as_only_for_when_the_user_asked_for_a_style():
    description = Field.model_json_schema()["properties"]["style"]["description"]
    assert "the user asked" in description and "Otherwise leave it out" in description


def test_every_question_has_a_skip_button_unless_the_config_turns_it_off():
    for fields in ([FEW], [MANY], TWO_FIELDS, [{"name": "customer_name", "label": "Customer"}]):
        assert '"user_cancel"' in form_for(fields, BOTH) and '"user_cancel"' in form_for(fields, ["basic"])
        assert '"user_cancel"' not in form_for(fields, BOTH, WidgetConfig(allow_cancel=False))
