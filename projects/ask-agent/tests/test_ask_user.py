"""The ask_user tool: pauses the real graph with a form, then continues with the answer."""

import asyncio
import json

import pytest
from langchain_core.messages import AIMessage
from langgraph.errors import GraphInterrupt  # noqa: F401  (documented behaviour: the run pauses)
from langgraph.types import Command
from pydantic import ValidationError

from ask_agent.context import SanContext
from ask_agent.forms import form_problems
from support import SYSTEM_PROMPT, FakeChat, collapse
from ask_agent.port import A2uiEvent
from ask_agent.san_agent import build_agent
from ask_agent.widgets import WidgetConfig

# Two options would be buttons with an 'other' box by default. These tests want the strict dropdown.
STRICT_DROPDOWN = WidgetConfig(allow=["text", "dropdown"], allow_other=False)


class ScriptedModel(FakeChat):
    offered: list = []

    def bind_tools(self, tools, **kwargs):
        self.offered.append(sorted(getattr(t, "name", None) or t["name"] for t in tools))
        return self


ASK = AIMessage(
    content="",
    tool_calls=[
        {
            "name": "ask_user",
            "args": {
                "title": "Which customer?",
                "fields": [{"name": "customer_name", "label": "Customer name", "placeholder": "Enter a name"}],
            },
            "id": "ask1",
        }
    ],
)
CONFIG = {"configurable": {"thread_id": "t1"}, "recursion_limit": 10}


def setup(*replies):
    model = ScriptedModel(messages=iter(replies), offered=[])
    return build_agent(model), model


def start(agent, widgets=None):
    messages = {"messages": [{"role": "user", "content": "customer details"}]}
    return asyncio.run(agent.ainvoke(messages, config=CONFIG, context=SanContext(user_name="x", widgets=widgets)))


def resume(agent, value, widgets=None):
    context = SanContext(user_name="x", widgets=widgets)
    return asyncio.run(agent.ainvoke(Command(resume=value), config=CONFIG, context=context))


def test_the_model_is_offered_ask_user_and_told_to_use_it():
    agent, model = setup(AIMessage(content="hi"))
    start(agent)
    assert "ask_user" in model.offered[0]
    assert "ask_user" in SYSTEM_PROMPT and "Do not write forms yourself" in SYSTEM_PROMPT


def test_calling_the_tool_pauses_the_run_with_a_form_for_the_page():
    agent, _ = setup(ASK)
    result = start(agent)
    (pause,) = result["__interrupt__"]
    (message,) = pause.value["a2ui"]
    assert "createSurface" in message
    assert form_problems([A2uiEvent(message)]) == []  # the button passes the field


def test_the_pause_describes_the_expected_answer():
    agent, _ = setup(ASK)
    (pause,) = start(agent)["__interrupt__"]
    schema = pause.value["answer_schema"]  # what the client is shown: the answer, without the decline
    assert schema["required"] == ["customer_name"]
    assert schema["properties"]["customer_name"]["minLength"] == 1
    assert schema["additionalProperties"] is False
    # what LangGraph checks a resume against: that answer, or a decline
    kinds = [option.get("title") or option.get("$ref") for option in pause.response_schema["anyOf"]]
    assert len(kinds) == 2 and any("Declined" in str(kind) for kind in kinds)


def test_the_answer_goes_back_to_the_model_as_the_tool_result():
    agent, _ = setup(ASK, AIMessage(content="Thanks."))
    start(agent)
    result = resume(agent, {"customer_name": "sajan"})
    tool_message = next(m for m in result["messages"] if m.type == "tool" and m.name == "ask_user")
    assert json.loads(tool_message.content) == {"customer_name": "sajan"}
    assert result["messages"][-1].text == "Thanks."


def test_the_answer_is_trimmed():
    agent, _ = setup(ASK, AIMessage(content="ok"))
    start(agent)
    result = resume(agent, {"customer_name": "  sajan  "})
    tool_message = next(m for m in result["messages"] if m.type == "tool" and m.name == "ask_user")
    assert json.loads(tool_message.content) == {"customer_name": "sajan"}


@pytest.mark.parametrize(
    "bad",
    [{"customer_name": ""}, {"customer_name": "   "}, {"other": "x"}, {"customer_name": "x", "extra": "y"}, {"customer_name": 5}],
)
def test_a_bad_answer_is_rejected_and_the_same_form_can_be_answered_again(bad):
    agent, _ = setup(ASK, AIMessage(content="done"))
    start(agent)
    with pytest.raises(ValidationError):
        resume(agent, bad)
    result = resume(agent, {"customer_name": "sajan"})  # still waiting for an answer
    assert result["messages"][-1].text == "done"


def test_an_empty_resume_is_ignored_and_the_run_keeps_waiting():
    agent, _ = setup(ASK, AIMessage(content="done"))
    start(agent)
    assert "__interrupt__" in resume(agent, {})
    assert resume(agent, {"customer_name": "sajan"})["messages"][-1].text == "done"


ASK_PICK = AIMessage(
    content="",
    tool_calls=[
        {
            "name": "ask_user",
            "args": {
                "title": "Which customer?",
                "fields": [{"name": "customer_name", "label": "Customer", "options": ["Sajan", "kunjumon"]}],
            },
            "id": "ask2",
        }
    ],
)


def test_a_dropdown_form_reaches_the_page_as_a_select():
    agent, _ = setup(ASK_PICK)
    (pause,) = start(agent, STRICT_DROPDOWN)["__interrupt__"]
    (message,) = pause.value["a2ui"]
    components = {c["id"]: c for c in message["createSurface"]["components"]}
    assert components["field_customer_name"]["component"] == "Select"
    assert form_problems([A2uiEvent(message)]) == []


def test_the_pause_lists_the_options_as_the_only_allowed_answers():
    agent, _ = setup(ASK_PICK)
    (pause,) = start(agent, STRICT_DROPDOWN)["__interrupt__"]
    assert pause.value["answer_schema"]["properties"]["customer_name"]["enum"] == ["Sajan", "kunjumon"]


def test_a_chosen_option_goes_back_to_the_model():
    agent, _ = setup(ASK_PICK, AIMessage(content="Thanks."))
    start(agent)
    result = resume(agent, {"customer_name": "kunjumon"})
    tool_message = next(m for m in result["messages"] if m.type == "tool" and m.name == "ask_user")
    assert json.loads(tool_message.content) == {"customer_name": "kunjumon"}


def test_an_answer_that_is_not_one_of_the_options_is_rejected_and_the_form_can_be_answered_again():
    agent, _ = setup(ASK_PICK, AIMessage(content="done"))
    start(agent, STRICT_DROPDOWN)
    with pytest.raises(ValidationError):
        resume(agent, {"customer_name": "somebody else"}, STRICT_DROPDOWN)
    assert resume(agent, {"customer_name": "Sajan"}, STRICT_DROPDOWN)["messages"][-1].text == "done"


def test_the_model_is_told_to_give_options_when_it_knows_the_valid_values():
    assert "options" in SYSTEM_PROMPT and "list_customers" in SYSTEM_PROMPT
