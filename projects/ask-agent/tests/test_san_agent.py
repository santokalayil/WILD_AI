"""Run the real Deep Agents graph with a scripted model: no API calls."""

import asyncio
import json
import uuid
from types import SimpleNamespace

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from ask_agent.context import SanContext
from ask_agent.forms import FormRejected
from ask_agent.port import A2uiEvent, Agent, TextEvent
from ask_agent.san_agent import SYSTEM_PROMPT, SanAgent, build_agent
from ask_agent.tools import get_customer_details
from ask_agent.widgets import WidgetConfig


class ScriptedModel(GenericFakeChatModel):
    """Plays back fixed replies and remembers the tools it was offered."""

    offered: list = []

    def bind_tools(self, tools, **kwargs):
        self.offered.append(sorted(getattr(t, "name", None) or t["name"] for t in tools))
        return self


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def run(agent, text, thread="t1", user="Test User"):
    config = {"configurable": {"thread_id": thread}, "recursion_limit": 10}
    messages = {"messages": [{"role": "user", "content": text}]}
    return asyncio.run(agent.ainvoke(messages, config=config, context=SanContext(user_name=user)))


def tool_outputs(result):
    return {m.name: m.content for m in result["messages"] if m.type == "tool"}


def test_the_agent_is_offered_the_three_tools():
    model = ScriptedModel(messages=iter([AIMessage(content="hi")]), offered=[])
    run(build_agent(model), "hello")
    assert {"agent_name", "user_name", "get_customer_details"} <= set(model.offered[0])


def test_user_name_comes_from_the_context():
    model = ScriptedModel(messages=iter([call("user_name"), AIMessage(content="done")]), offered=[])
    result = run(build_agent(model), "who am i", user="Pat Example")
    assert tool_outputs(result)["user_name"] == "Pat Example"
    assert result["messages"][-1].text == "done"


def test_agent_name_tool_answers():
    model = ScriptedModel(messages=iter([call("agent_name"), AIMessage(content="done")]), offered=[])
    result = run(build_agent(model), "who are you")
    assert "SanAI" in tool_outputs(result)["agent_name"]


def test_a_customer_that_exists_and_one_that_does_not():
    assert "sales executive" in get_customer_details.invoke({"customer_name": "sajan"})
    assert "not found" in get_customer_details.invoke({"customer_name": "nobody"})


def test_the_same_thread_remembers_the_earlier_turn_and_another_thread_does_not():
    model = ScriptedModel(messages=iter([AIMessage(content="one"), AIMessage(content="two"), AIMessage(content="three")]), offered=[])
    agent = build_agent(model)
    run(agent, "first", thread="a")
    again = run(agent, "second", thread="a")
    other = run(agent, "second", thread="b")
    assert [m.content for m in again["messages"] if m.type == "human"] == ["first", "second"]
    assert [m.content for m in other["messages"] if m.type == "human"] == ["second"]


def test_the_system_prompt_has_our_rules_and_the_a2ui_instructions():
    assert "never use update=true" in SYSTEM_PROMPT
    assert "<a2ui>" in SYSTEM_PROMPT


# --- SanAgent: the adapter that plugs the graph into the Agent port -------------------

FORM_REPLY = """Which customer?

<a2ui>
surface("f1")
$/form/c = ""
field = TextField("Name", $/form/c, "Type a name", "shortText")
label = Text("Go")
submit = Button(label, "primary", Event("go", {c: $/form/c}))
root = Card(Column([field, submit]))
</a2ui>"""


def turn(agent, message, session="s1", renderer_capabilities=None):
    async def go():
        return [e async for e in agent.run_turn(session, message, renderer_capabilities=renderer_capabilities)]

    return asyncio.run(go())


class SpyGraph:
    """Stands in for the compiled graph and records how it was called."""

    def __init__(self):
        self.calls = []

    async def ainvoke(self, messages, config=None, context=None):
        self.calls.append((messages, config, context))
        return {"messages": [AIMessage(content="ok")]}

    async def aget_state(self, config):
        return SimpleNamespace(interrupts=())  # nothing is waiting for an answer


def scripted_agent(*replies, user_name="Test User"):
    model = ScriptedModel(messages=iter(replies), offered=[])
    return SanAgent(build_agent(model), user_name=user_name)


def test_san_agent_is_an_agent():
    assert issubclass(SanAgent, Agent)


def test_a_plain_reply_becomes_one_text_event():
    assert turn(scripted_agent(AIMessage(content="hello there")), "hi") == [TextEvent("hello there")]


def test_a_reply_with_a_form_becomes_text_then_a2ui():
    events = turn(scripted_agent(AIMessage(content=FORM_REPLY)), "give me the customer details")
    assert events[0] == TextEvent("Which customer?")
    assert isinstance(events[1], A2uiEvent) and "createSurface" in events[1].message


def test_the_message_reaches_the_agent_as_a_user_message():
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="x"), '{"action": {"name": "a"}}')
    assert spy.calls[0][0] == {"messages": [{"role": "user", "content": '{"action": {"name": "a"}}'}]}


def test_the_session_id_is_the_thread_id_in_config_and_metadata():
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="x"), "hi", session="sess-7")
    config = spy.calls[0][1]
    assert config["configurable"]["thread_id"] == "sess-7"
    assert config["metadata"]["thread_id"] == "sess-7"
    assert config["recursion_limit"] == 10


def test_every_turn_gets_its_own_run_id():
    spy = SpyGraph()
    agent = SanAgent(spy, user_name="x")
    turn(agent, "one")
    turn(agent, "two")
    first, second = (call[1]["run_id"] for call in spy.calls)
    assert isinstance(first, uuid.UUID) and first != second


def test_the_user_name_goes_into_the_context():
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="Pat Example"), "hi")
    assert spy.calls[0][2].user_name == "Pat Example"


def test_the_same_session_remembers_across_turns_through_run_turn():
    agent = scripted_agent(AIMessage(content="one"), AIMessage(content="two"), AIMessage(content="three"))
    turn(agent, "first", session="a")
    turn(agent, "second", session="a")
    turn(agent, "second", session="b")
    state_a = agent.graph.get_state({"configurable": {"thread_id": "a"}}).values["messages"]
    state_b = agent.graph.get_state({"configurable": {"thread_id": "b"}}).values["messages"]
    assert [m.content for m in state_a if m.type == "human"] == ["first", "second"]
    assert [m.content for m in state_b if m.type == "human"] == ["second"]


def test_a_turn_logs_what_came_in_and_the_surface_it_sent_out(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="ask_agent")
    turn(scripted_agent(AIMessage(content=FORM_REPLY)), "give me the customer details", session="sess-3")
    logged = "\n".join(r.getMessage() for r in caplog.records)
    assert "sess-3" in logged
    assert "text (28 chars)" in logged
    assert "createSurface surface=f1" in logged
    assert "TextField value=/form/c" in logged
    assert "give me the customer details" not in logged


# --- checking model-written forms, and retrying once ----------------------------------

BAD_FORM = """Which customer?

<a2ui>
surface("bad1")
$/form/name = ""
field = TextField("Name", $/form/name, "Type a name", "shortText")
label = Text("Go")
submit = Button(label, "primary", Event("submit_name", {}))
root = Card(Column([field, submit]))
</a2ui>"""

GOOD_FORM = """Which customer?

<a2ui>
surface("good1")
$/form/name = ""
field = TextField("Name", $/form/name, "Type a name", "shortText")
label = Text("Go")
submit = Button(label, "primary", Event("submit_name", {name: $/form/name}))
root = Card(Column([field, submit]))
</a2ui>"""

GHOST_UPDATE = '<a2ui>\nsurface("ghost", update=true)\nroot = Card(Column([]))\n</a2ui>'


def surface_ids(events):
    return [e.message["createSurface"]["surfaceId"] for e in events if isinstance(e, A2uiEvent) and "createSurface" in e.message]


def test_a_form_whose_button_passes_nothing_is_retried_and_the_good_one_is_sent():
    agent = scripted_agent(AIMessage(content=BAD_FORM), AIMessage(content=GOOD_FORM))
    events = turn(agent, "customer details")
    assert surface_ids(events) == ["good1"]
    humans = [m.content for m in agent.graph.get_state({"configurable": {"thread_id": "s1"}}).values["messages"] if m.type == "human"]
    assert len(humans) == 2 and "/form/name" in humans[1]


def test_invalid_a2ui_text_is_retried_too():
    agent = scripted_agent(AIMessage(content=GHOST_UPDATE), AIMessage(content=GOOD_FORM))
    assert surface_ids(turn(agent, "customer details")) == ["good1"]


def test_two_bad_forms_in_a_row_are_rejected_with_the_reasons():
    agent = scripted_agent(AIMessage(content=BAD_FORM), AIMessage(content=BAD_FORM))
    with pytest.raises(FormRejected) as error:
        turn(agent, "customer details")
    assert "/form/name" in str(error.value)


def test_the_retry_is_a_new_run_with_its_own_run_id():
    class Replies(SpyGraph):
        async def ainvoke(self, messages, config=None, context=None):
            self.calls.append((messages, config, context))
            return {"messages": [AIMessage(content=BAD_FORM if len(self.calls) == 1 else GOOD_FORM)]}

    spy = Replies()
    turn(SanAgent(spy, user_name="x"), "customer details")
    assert len(spy.calls) == 2
    assert spy.calls[0][1]["run_id"] != spy.calls[1][1]["run_id"]
    assert spy.calls[1][0]["messages"][0]["role"] == "user"


# --- ask_user: show the form when the run pauses, resume when the click arrives -------

ASK_CALL = AIMessage(
    content="",
    tool_calls=[{
        "name": "ask_user",
        "args": {"title": "Which customer?", "fields": [{"name": "customer_name", "label": "Customer name"}]},
        "id": "ask1",
    }],
)


def click(name="user_answer", **context):
    return json.dumps({"version": "1.0", "action": {"name": name, "surfaceId": "ask-x", "context": context}})


def tool_message(agent, session="s1"):
    state = agent.graph.get_state({"configurable": {"thread_id": session}}).values["messages"]
    return next((json.loads(m.content) for m in state if m.type == "tool" and m.name == "ask_user"), None)


def test_a_paused_run_shows_the_form_built_in_code():
    events = turn(scripted_agent(ASK_CALL), "customer details")
    assert len(events) == 1 and isinstance(events[0], A2uiEvent)
    assert "createSurface" in events[0].message


def test_the_click_resumes_the_run_and_the_model_gets_the_answer():
    agent = scripted_agent(ASK_CALL, AIMessage(content="Thanks, sajan."))
    turn(agent, "customer details")
    assert turn(agent, click(customer_name="sajan")) == [TextEvent("Thanks, sajan.")]
    assert tool_message(agent) == {"customer_name": "sajan"}


def test_a_blank_answer_is_refused_in_words_and_the_form_stays_open():
    agent = scripted_agent(ASK_CALL, AIMessage(content="done"))
    turn(agent, "customer details")
    (refusal,) = turn(agent, click(customer_name="  "))
    assert isinstance(refusal, TextEvent) and "fill in" in refusal.text
    assert turn(agent, click(customer_name="sajan")) == [TextEvent("done")]


def test_an_empty_click_is_refused_the_same_way():
    agent = scripted_agent(ASK_CALL, AIMessage(content="done"))
    turn(agent, "customer details")
    (refusal,) = turn(agent, click())
    assert isinstance(refusal, TextEvent) and "fill in" in refusal.text
    assert turn(agent, click(customer_name="sajan")) == [TextEvent("done")]


def test_typed_text_while_a_form_waits_does_not_start_a_new_run():
    agent = scripted_agent(ASK_CALL, AIMessage(content="done"))
    turn(agent, "customer details")
    (reply,) = turn(agent, "hello?")
    assert isinstance(reply, TextEvent) and "form" in reply.text
    assert turn(agent, click(customer_name="sajan")) == [TextEvent("done")]  # the script was not used up


def test_a_click_for_another_event_is_not_an_answer():
    agent = scripted_agent(ASK_CALL, AIMessage(content="done"))
    turn(agent, "customer details")
    (reply,) = turn(agent, click(name="something_else", customer_name="sajan"))
    assert isinstance(reply, TextEvent) and "form" in reply.text


def test_a_click_with_nothing_waiting_is_just_a_user_message():
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="x"), click(customer_name="sajan"))
    assert spy.calls[0][0]["messages"][0]["role"] == "user"


def test_other_sessions_are_not_waiting():
    agent = scripted_agent(ASK_CALL, AIMessage(content="plain"))
    turn(agent, "customer details", session="a")
    assert turn(agent, "hi", session="b") == [TextEvent("plain")]


def test_a_paused_form_is_logged_like_any_other_surface(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="ask_agent")
    turn(scripted_agent(ASK_CALL), "customer details", session="sess-9")
    logged = "\n".join(r.getMessage() for r in caplog.records)
    assert "createSurface" in logged and "customer_name" in logged


def test_the_customer_lookup_ignores_case_and_surrounding_spaces():
    for typed in ("sajan", "Sajan", "SAJAN", "  sajan "):
        assert "sales executive" in get_customer_details.invoke({"customer_name": typed})
    assert "farmer" in get_customer_details.invoke({"customer_name": "Kunjumon"})
    assert "not found" in get_customer_details.invoke({"customer_name": "nobody"})


def test_the_user_id_is_in_the_trace_metadata_but_not_the_user_name():
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="Pat Example", user_id="u-42"), "hi")
    metadata = spy.calls[0][1]["metadata"]
    assert metadata["user_id"] == "u-42"
    assert "Pat Example" not in json.dumps(spy.calls[0][1], default=str)


def test_without_a_login_the_user_id_is_a_fixed_placeholder():
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="x"), "hi")
    assert spy.calls[0][1]["metadata"]["user_id"] == "demo-user"


SALES_ROWS = [{"month": "Jan", "sales": 120}, {"month": "Feb", "sales": 90}]


def chart_call():
    return call(
        "show_chart",
        title="Sajan's sales",
        chart_type="line",
        x_key="month",
        series=[{"key": "sales", "label": "Sales"}],
        data=SALES_ROWS,
    )


def test_the_agent_is_offered_the_sales_and_chart_tools():
    model = ScriptedModel(messages=iter([AIMessage(content="hi")]), offered=[])
    run(build_agent(model), "hello")
    assert {"get_sales", "show_chart"} <= set(model.offered[0])


def test_a_chart_the_model_asked_for_reaches_the_page_after_its_text():
    agent = scripted_agent(call("get_sales", customer_name="Sajan"), chart_call(), AIMessage(content="Here are Sajan's sales."))
    events = turn(agent, "show me Sajan's sales")
    assert events[0] == TextEvent("Here are Sajan's sales.")
    assert isinstance(events[1], A2uiEvent) and len(events) == 2
    chart = {c["id"]: c for c in events[1].message["createSurface"]["components"]}["chart"]
    assert chart["component"] == "Chart" and chart["data"] == SALES_ROWS


def test_a_chart_is_sent_once_and_not_again_on_the_next_turn():
    agent = scripted_agent(chart_call(), AIMessage(content="Here it is."), AIMessage(content="Anything else?"))
    first = turn(agent, "chart please", session="s")
    second = turn(agent, "thanks", session="s")
    assert sum(isinstance(e, A2uiEvent) for e in first) == 1
    assert second == [TextEvent("Anything else?")]


def test_a_chart_that_cannot_be_drawn_is_sent_back_to_the_model_not_to_the_page():
    bad = call("show_chart", title="x", chart_type="line", x_key="month", series=[{"key": "sales"}], data=[{"month": "Jan", "sales": "lots"}])
    events = turn(scripted_agent(bad, AIMessage(content="Sorry, I could not draw it.")), "chart please")
    assert events == [TextEvent("Sorry, I could not draw it.")]


def table_call():
    return call(
        "show_table",
        title="Customers",
        columns=[{"key": "name", "label": "Name"}, {"key": "role"}],
        rows=[{"name": "Sajan", "role": "Sales executive"}],
    )


def stats_call():
    return call("show_stats", title="Sajan", stats=[{"label": "Total sales", "value": 850}])


def test_the_agent_is_offered_the_table_and_stats_tools():
    model = ScriptedModel(messages=iter([AIMessage(content="hi")]), offered=[])
    run(build_agent(model), "hello")
    assert {"list_customers", "get_sales_summary", "show_table", "show_stats"} <= set(model.offered[0])


def test_a_table_and_stats_the_model_asked_for_reach_the_page_after_its_text():
    agent = scripted_agent(table_call(), stats_call(), AIMessage(content="Here you go."))
    events = turn(agent, "show customers and totals")
    assert events[0] == TextEvent("Here you go.")
    assert [e.message["createSurface"]["components"][1]["component"] for e in events[1:]] == ["Table", "Row"]


def test_the_catalogs_the_client_supports_are_in_the_trace_metadata():
    from ask_agent.catalog import ASK_CATALOG_ID
    from ask_agent.reply import CATALOG

    spy = SpyGraph()
    caps = {"1.0": {"supportedCatalogIds": [CATALOG.catalog_id, ASK_CATALOG_ID]}}
    turn(SanAgent(spy, user_name="x"), "hi", renderer_capabilities=caps)
    assert spy.calls[0][1]["metadata"]["a2ui_catalogs"] == ["basic", "ask"]


def test_when_the_client_sent_no_capabilities_the_metadata_does_not_claim_any():
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="x"), "hi")
    assert "a2ui_catalogs" not in spy.calls[0][1]["metadata"]


def test_the_widget_config_goes_to_the_graph_with_every_turn():
    custom = WidgetConfig(allow=["text"], allow_other=False)
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="x", widgets=custom), "hi")
    assert spy.calls[0][2].widgets is custom
    spy = SpyGraph()
    turn(SanAgent(spy, user_name="x"), "hi")
    assert spy.calls[0][2].widgets == WidgetConfig()  # the shipped file: everything allowed
