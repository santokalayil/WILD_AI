"""Run the real Deep Agents graph with a scripted model: no API calls."""

import asyncio
import json
import uuid
from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessage, AIMessageChunk

from ask_agent.context import SanContext
from ask_agent.forms import FormRejected
from support import SYSTEM_PROMPT, FakeChat, collapse, demo_tool, system_prompt
from ask_agent.port import ANSWER_EVENT, CANCEL_EVENT, A2uiEvent, Agent, InterruptEvent, ResumeError, TextEvent, action_message, cancelled, parse_action
from ask_agent.san_agent import SanAgent, build_agent
from ask_agent.widgets import WidgetConfig

get_customer_details = demo_tool("get_customer_details")  # the customer tools live in the demo bundle


class ScriptedModel(FakeChat):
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


def test_the_system_prompt_has_our_rules_and_the_a2ui_instructions_when_the_guide_is_on():
    text = system_prompt("all", WidgetConfig(a2ui_prompt="full"))
    assert "never use update=true" in text
    assert "<a2ui>" in text
    assert "never use placeholders" in SYSTEM_PROMPT.lower() or "Never use placeholders" in SYSTEM_PROMPT  # our own rules are always there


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


def raw_turn(agent, message, session="s1", renderer_capabilities=None):
    async def go():
        return [e async for e in agent.run_turn(session, message, renderer_capabilities=renderer_capabilities)]

    return asyncio.run(go())


def turn(agent, message, session="s1", renderer_capabilities=None):
    """The turn as the page ends up showing it: streamed pieces folded back into whole messages."""
    return collapse(raw_turn(agent, message, session, renderer_capabilities))


class SpyGraph:
    """Stands in for the compiled graph and records how it was called."""

    def __init__(self):
        self.calls = []

    async def astream(self, messages, config=None, context=None, **kwargs):
        self.calls.append((messages, config, context))
        yield {"type": "messages", "ns": (), "data": (AIMessageChunk(content="ok", id="m1"), {})}

    async def aget_state(self, config):
        # nothing is waiting for an answer, and the turn's messages are the ones the run left behind
        return SimpleNamespace(interrupts=(), values={"messages": [AIMessage(content="ok")]})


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
    assert config["recursion_limit"] == 20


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
        async def astream(self, messages, config=None, context=None, **kwargs):
            self.calls.append((messages, config, context))
            text = BAD_FORM if len(self.calls) == 1 else GOOD_FORM
            yield {"type": "messages", "ns": (), "data": (AIMessageChunk(content=text, id=f"m{len(self.calls)}"), {})}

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


ASK_CALL_AGAIN = AIMessage(
    content="",
    tool_calls=[{
        "name": "ask_user",
        "id": "ask-again",
        "args": {"title": "Which customer?", "fields": [{"name": "customer_name", "label": "Customer name"}]},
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


def test_typed_text_while_a_form_waits_skips_it_and_the_text_gets_its_own_answer():
    agent = scripted_agent(ASK_CALL, AIMessage(content="Understood, no customer then."), AIMessage(content="Here are the sales."))
    turn(agent, "customer details")
    assert turn(agent, "show me the sales") == [TextEvent("Understood, no customer then."), TextEvent("Here are the sales.")]
    (result,) = tool_results(agent)
    assert result["cancelled"] is True and pending_ids(agent) == set()  # the form was skipped, not left open
    state = agent.graph.get_state({"configurable": {"thread_id": "s1"}}).values["messages"]
    assert [m.content for m in state if m.type == "human"] == ["customer details", "show me the sales"]


def test_typed_text_while_two_forms_wait_skips_both():
    agent = scripted_agent(two_asks(), AIMessage(content="Fine."), AIMessage(content="Hello."))
    turn(agent, "two customers")
    assert turn(agent, "hello") == [TextEvent("Fine."), TextEvent("Hello.")]
    assert len(tool_results(agent)) == 2 and all(r.get("cancelled") for r in tool_results(agent))
    assert pending_ids(agent) == set()


def test_typed_text_after_a_skipped_form_that_asks_again_leaves_the_new_form_open():
    agent = scripted_agent(ASK_CALL, ASK_CALL_AGAIN, AIMessage(content="never reached"))
    turn(agent, "customer details")
    events = raw_turn(agent, "hello")
    assert [e for e in events if isinstance(e, InterruptEvent)]  # the model asked again after the skip
    assert len(pending_ids(agent)) == 1  # one open question, and the typed text did not run on top of it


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
    said_with_the_chart = AIMessage(content="Here are Sajan's sales.", tool_calls=chart_call().tool_calls)
    agent = scripted_agent(call("get_sales", customer_name="Sajan"), said_with_the_chart)
    events = turn(agent, "show me Sajan's sales")
    assert events[0] == TextEvent("Here are Sajan's sales.")
    assert isinstance(events[1], A2uiEvent) and len(events) == 2
    chart = {c["id"]: c for c in events[1].message["createSurface"]["components"]}["chart"]
    assert chart["component"] == "Chart" and chart["data"] == SALES_ROWS


def test_a_chart_is_sent_once_and_not_again_on_the_next_turn():
    agent = scripted_agent(chart_call(), AIMessage(content="Anything else?"))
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
    together = AIMessage(content="Here you go.", tool_calls=[*table_call().tool_calls, *stats_call().tool_calls])
    agent = scripted_agent(together)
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


# --- the turn ends right after the widgets are drawn (no extra model call just to say a closing line) ---


def counted_agent(*replies, widgets=None):
    model = ScriptedModel(messages=iter(replies), offered=[])
    return model, SanAgent(build_agent(model), user_name="Test User", widgets=widgets)


def test_the_turn_ends_right_after_a_chart_is_drawn():
    model, agent = counted_agent(
        call("get_sales", customer_name="Sajan"), chart_call(), AIMessage(content="A closing line nobody needs.")
    )
    events = turn(agent, "show me Sajan's sales")
    assert len(model.offered) == 2  # the data, then the chart: no third call
    assert len(events) == 1 and isinstance(events[0], A2uiEvent)


def test_the_sentence_written_with_the_widget_call_is_still_said_first():
    intro = AIMessage(content="Here are Sajan's sales.", tool_calls=chart_call().tool_calls)
    model, agent = counted_agent(call("get_sales", customer_name="Sajan"), intro)
    events = turn(agent, "show me Sajan's sales")
    assert events[0] == TextEvent("Here are Sajan's sales.")
    assert isinstance(events[1], A2uiEvent) and len(events) == 2
    assert len(model.offered) == 2


def test_widgets_called_together_are_all_drawn_and_end_the_turn():
    both = AIMessage(content="", tool_calls=[*table_call().tool_calls, *stats_call().tool_calls])
    model, agent = counted_agent(both, AIMessage(content="never asked for"))
    events = turn(agent, "show customers and totals")
    assert len(model.offered) == 1
    assert [e.message["createSurface"]["components"][1]["component"] for e in events] == ["Table", "Row"]


def test_the_turn_goes_on_when_a_data_tool_was_called_together_with_a_widget():
    together = AIMessage(content="", tool_calls=[*call("get_sales", customer_name="Sajan").tool_calls, *chart_call().tool_calls])
    model, agent = counted_agent(together, AIMessage(content="Done."))
    events = turn(agent, "show me Sajan's sales")
    assert len(model.offered) == 2 and events[-1] == TextEvent("Done.")  # the chart is drawn first, then the words
    assert any(isinstance(e, A2uiEvent) for e in events[:-1])


def test_a_chart_that_failed_does_not_end_the_turn_so_the_model_can_try_again():
    bad = call("show_chart", title="x", chart_type="line", x_key="month", series=[{"key": "sales"}], data=[{"month": "Jan", "sales": "lots"}])
    model, agent = counted_agent(bad, chart_call())
    events = turn(agent, "chart please")
    assert len(model.offered) == 2
    assert sum(isinstance(e, A2uiEvent) for e in events) == 1


def test_the_config_can_turn_the_early_end_off():
    model, agent = counted_agent(chart_call(), AIMessage(content="Here it is."), widgets=WidgetConfig(end_turn_after_widgets=False))
    events = turn(agent, "chart please")
    assert len(model.offered) == 2 and events[-1] == TextEvent("Here it is.")
    assert isinstance(events[0], A2uiEvent)  # the chart is drawn as soon as it is ready, the words follow


def test_a_form_question_is_not_cut_short():
    model, agent = counted_agent(AIMessage(content="Which customer?"))
    assert turn(agent, "details please") == [TextEvent("Which customer?")]


def test_a_new_user_message_after_a_drawn_chart_still_reaches_the_model():
    from langchain_core.messages import HumanMessage, ToolMessage

    from ask_agent.end_turn import drew_only_widgets

    asked = [HumanMessage("chart"), AIMessage(content="", tool_calls=chart_call().tool_calls)]
    drawn = [*asked, ToolMessage("drawn", tool_call_id="show_chart")]
    assert drew_only_widgets(drawn)
    assert not drew_only_widgets([*drawn, HumanMessage("thanks")])
    assert not drew_only_widgets(asked)  # not answered yet
    assert not drew_only_widgets([HumanMessage("hi")])
    assert not drew_only_widgets([*asked, ToolMessage("bad", tool_call_id="show_chart", status="error")])


def test_every_turn_logs_its_token_usage_but_never_the_text(caplog):
    import logging

    from langchain_core.messages import AIMessage as AI

    reply = AI(
        content="a secret answer",
        usage_metadata={
            "input_tokens": 9000,
            "output_tokens": 12,
            "total_tokens": 9012,
            "input_token_details": {"cache_read": 8900, "cache_creation": 100},
        },
        response_metadata={"response_cost": 0.0001},
    )
    with caplog.at_level(logging.INFO, logger="ask_agent.san_agent"):
        turn(scripted_agent(reply), "a secret question")
    usage = [r.getMessage() for r in caplog.records if "usage calls=" in r.getMessage()]
    assert len(usage) == 1 and "cached=8900 (99%)" in usage[0] and "session=s1" in usage[0]
    assert "a secret" not in caplog.text


def test_the_agent_can_make_five_tool_rounds_and_answer_in_one_turn():
    """Each round costs the graph three steps (the early-end middleware's, the model's and the tools'), so the old cap
    of 10 cut a compare-two-customers turn short. The cap must not cut a normal turn short."""
    rounds = [call("user_name") for _ in range(5)]
    agent = scripted_agent(*rounds, AIMessage(content="All done."))
    assert turn(agent, "look a lot of things up") == [TextEvent("All done.")]


# --- the pause is also reported as an interrupt, for clients that speak AG-UI ----------

def test_a_paused_run_ends_with_an_interrupt_after_the_form():
    events = raw_turn(scripted_agent(ASK_CALL), "customer details")
    assert [type(e) for e in events if isinstance(e, (A2uiEvent, InterruptEvent))] == [A2uiEvent, InterruptEvent]
    assert isinstance(events[-1], InterruptEvent)  # the pause is the last thing said
    pause = events[-1]
    assert isinstance(pause, InterruptEvent)
    assert pause.id and pause.reason == "input_required"
    assert "customer_name" in pause.response_schema["properties"]  # what an answer must look like


def test_no_interrupt_when_the_run_did_not_pause():
    events = raw_turn(scripted_agent(AIMessage(content="Hello.")), "hi")
    assert not any(isinstance(e, InterruptEvent) for e in events)


def test_a_form_that_is_still_open_reports_the_same_interrupt_again():
    agent = scripted_agent(ASK_CALL)
    first = raw_turn(agent, "customer details")[-1]
    # the answer was blank, so the form is still open: the same pause, the same id
    (refusal,) = [e for e in raw_turn(agent, click(customer_name="  ")) if isinstance(e, TextEvent)]  # (the question's call is reported again too)
    assert "fill in" in refusal.text
    assert first.id == agent.graph.get_state({"configurable": {"thread_id": "s1"}}).interrupts[0].id


def test_action_message_is_what_parse_action_reads_back():
    text = action_message(ANSWER_EVENT, {"customer_name": "sajan"})
    assert parse_action(text) == {"name": ANSWER_EVENT, "context": {"customer_name": "sajan"}}


def test_the_whole_round_trip_over_ag_ui_pause_then_resume():
    """Run 1 ends paused with an interrupt; run 2, a resume, continues the same run and the model gets the answer."""
    from fastapi.testclient import TestClient

    from ask_agent.app import create_app

    agent = scripted_agent(ASK_CALL, AIMessage(content="Thanks, sajan."))
    client = TestClient(create_app(agent))

    def run(body):
        text = client.post("/ag-ui", json=body).text.replace("\r\n", "\n")
        return [json.loads(l[6:]) for l in text.split("\n") if l.startswith("data: ")]

    base = {"threadId": "rt", "state": {}, "tools": [], "context": [], "forwardedProps": {}}
    first = run({**base, "runId": "r1", "messages": [{"id": "m1", "role": "user", "content": "customer details"}]})
    outcome = first[-1]["outcome"]
    assert first[-1]["type"] == "RUN_FINISHED" and outcome["type"] == "interrupt"
    (pause,) = outcome["interrupts"]
    assert "customer_name" in pause["responseSchema"]["properties"]

    second = run({
        **base, "runId": "r2",
        "messages": [{"id": "m1", "role": "user", "content": "customer details"}],  # the history comes again
        "resume": [{"interruptId": pause["id"], "status": "resolved", "payload": {"customer_name": "sajan"}}],
    })
    assert second[-1]["type"] == "RUN_FINISHED" and "outcome" not in second[-1]
    assert "Thanks, sajan." in "".join(e["delta"] for e in second if e["type"] == "TEXT_MESSAGE_CONTENT")
    assert tool_message(agent, "rt") == {"customer_name": "sajan"}


# --- answers by interrupt id (the AG-UI resume): checked against what is really pending ---------------

def answered(agent, answers, session="s1"):
    async def go():
        return [e async for e in agent.run_turn(session, "", answers=answers)]

    return collapse(asyncio.run(go()))


def pending_ids(agent, session="s1"):
    return {i.id for i in agent.graph.get_state({"configurable": {"thread_id": session}}).interrupts}


def two_asks():
    def ask(call_id, label):
        return {"name": "ask_user", "id": call_id,
                "args": {"title": label, "fields": [{"name": "customer_name", "label": label}]}}

    return AIMessage(content="", tool_calls=[ask("ask1", "First customer"), ask("ask2", "Second customer")])


def test_an_answer_by_the_interrupt_id_resumes_the_run():
    agent = scripted_agent(ASK_CALL, AIMessage(content="Thanks, sajan."))
    pause = raw_turn(agent, "customer details")[-1]
    assert answered(agent, {pause.id: {"customer_name": "sajan"}}) == [TextEvent("Thanks, sajan.")]
    assert tool_message(agent) == {"customer_name": "sajan"}


def test_an_answer_for_an_id_that_is_not_pending_is_refused_and_the_question_stays_open():
    agent = scripted_agent(ASK_CALL, AIMessage(content="done"))
    pause = raw_turn(agent, "customer details")[-1]
    with pytest.raises(ResumeError):
        answered(agent, {"not-the-id": {"customer_name": "sajan"}})
    assert pending_ids(agent) == {pause.id}  # nothing ran, nothing was lost
    assert answered(agent, {pause.id: {"customer_name": "sajan"}}) == [TextEvent("done")]


def test_an_answer_with_nothing_waiting_is_refused():
    agent = scripted_agent(AIMessage(content="Hello."))
    turn(agent, "hi")
    with pytest.raises(ResumeError):
        answered(agent, {"x": {"customer_name": "sajan"}})


def test_two_questions_at_once_are_both_answered_in_one_resume():
    agent = scripted_agent(two_asks(), AIMessage(content="Both done."))
    pauses = [e for e in raw_turn(agent, "two customers") if isinstance(e, InterruptEvent)]
    assert len(pauses) == 2 and len({p.id for p in pauses}) == 2
    out = answered(agent, {pauses[0].id: {"customer_name": "a"}, pauses[1].id: {"customer_name": "b"}})
    assert out == [TextEvent("Both done.")]
    state = agent.graph.get_state({"configurable": {"thread_id": "s1"}}).values["messages"]
    assert sorted(json.loads(m.content)["customer_name"] for m in state if m.type == "tool") == ["a", "b"]


def test_answering_only_one_of_two_open_questions_is_refused():
    agent = scripted_agent(two_asks(), AIMessage(content="done"))
    pauses = [e for e in raw_turn(agent, "two customers") if isinstance(e, InterruptEvent)]
    with pytest.raises(ResumeError):  # omission is not abandonment: the spec says the list must cover every open one
        answered(agent, {pauses[0].id: {"customer_name": "a"}})
    assert pending_ids(agent) == {p.id for p in pauses}


def test_a_blank_answer_by_id_is_refused_in_words_and_the_question_stays_open():
    agent = scripted_agent(ASK_CALL, AIMessage(content="done"))
    pause = raw_turn(agent, "customer details")[-1]
    (refusal,) = answered(agent, {pause.id: {"customer_name": "  "}})
    assert isinstance(refusal, TextEvent) and "fill in" in refusal.text
    assert pending_ids(agent) == {pause.id}
    (refusal,) = answered(agent, {pause.id: {}})
    assert "fill in" in refusal.text


def ag_ui_client(agent):
    from fastapi.testclient import TestClient

    from ask_agent.app import create_app

    client = TestClient(create_app(agent))

    def run(run_id, resume=None, text="customer details"):
        body = {"threadId": "rt2", "runId": run_id, "state": {}, "tools": [], "context": [], "forwardedProps": {},
                "messages": [{"id": "m1", "role": "user", "content": text}]}
        if resume:
            body["resume"] = resume
        out = client.post("/ag-ui", json=body).text.replace("\r\n", "\n")
        return [json.loads(line[6:]) for line in out.split("\n") if line.startswith("data: ")]

    return run


def test_over_ag_ui_a_wrong_id_ends_the_run_with_an_error_and_the_right_id_still_works_after():
    run = ag_ui_client(scripted_agent(ASK_CALL, AIMessage(content="Thanks, sajan.")))
    (pause,) = run("r1")[-1]["outcome"]["interrupts"]
    wrong = run("r2", [{"interruptId": "nope", "status": "resolved", "payload": {"customer_name": "sajan"}}])
    assert [e["type"] for e in wrong][-1] == "RUN_ERROR" and wrong[-1]["code"] == "invalid_resume"
    right = run("r3", [{"interruptId": pause["id"], "status": "resolved", "payload": {"customer_name": "sajan"}}])
    assert right[-1]["type"] == "RUN_FINISHED" and "Thanks, sajan." in "".join(e.get("delta", "") for e in right)


def test_over_ag_ui_two_open_questions_come_back_as_two_interrupts_and_one_resume_answers_both():
    run = ag_ui_client(scripted_agent(two_asks(), AIMessage(content="Both done.")))
    first = run("r1")
    interrupts = first[-1]["outcome"]["interrupts"]
    assert len(interrupts) == 2 and sum(e["type"] == "ACTIVITY_SNAPSHOT" for e in first) == 2
    one_only = run("r2", [{"interruptId": interrupts[0]["id"], "status": "resolved", "payload": {"customer_name": "a"}}])
    assert one_only[-1]["type"] == "RUN_ERROR"  # omission is not abandonment
    both = run("r3", [{"interruptId": i["id"], "status": "resolved", "payload": {"customer_name": n}}
                      for i, n in zip(interrupts, "ab")])
    assert both[-1]["type"] == "RUN_FINISHED" and "Both done." in "".join(e.get("delta", "") for e in both)


# --- a question the user walked away from: the agent is told, and carries on -------------------------

def tool_results(agent, session="s1"):
    state = agent.graph.get_state({"configurable": {"thread_id": session}}).values["messages"]
    return sorted((json.loads(m.content) for m in state if m.type == "tool"), key=lambda r: str(r))


def test_a_cancelled_question_tells_the_model_and_the_run_carries_on():
    agent = scripted_agent(ASK_CALL, AIMessage(content="Understood, no customer then."))
    pause = raw_turn(agent, "customer details")[-1]
    assert answered(agent, {pause.id: cancelled()}) == [TextEvent("Understood, no customer then.")]
    (result,) = tool_results(agent)
    assert result["cancelled"] is True and "not to answer" in result["note"]
    assert pending_ids(agent) == set()


def test_one_answered_and_one_cancelled_in_the_same_resume():
    agent = scripted_agent(two_asks(), AIMessage(content="Done."))
    a, b = [e for e in raw_turn(agent, "two customers") if isinstance(e, InterruptEvent)]
    assert answered(agent, {a.id: {"customer_name": "sajan"}, b.id: cancelled()}) == [TextEvent("Done.")]
    results = tool_results(agent)
    assert {"customer_name": "sajan"} in results and any(r.get("cancelled") for r in results)


def test_all_open_questions_cancelled():
    agent = scripted_agent(two_asks(), AIMessage(content="Fine."))
    a, b = [e for e in raw_turn(agent, "two customers") if isinstance(e, InterruptEvent)]
    assert answered(agent, {a.id: cancelled(), b.id: cancelled()}) == [TextEvent("Fine.")]
    assert all(r.get("cancelled") for r in tool_results(agent)) and pending_ids(agent) == set()


def test_something_that_is_neither_an_answer_nor_a_cancel_is_still_refused():
    agent = scripted_agent(ASK_CALL, AIMessage(content="done"))
    pause = raw_turn(agent, "customer details")[-1]
    (refusal,) = answered(agent, {pause.id: {"cancelled": False}})
    assert "fill in" in refusal.text and pending_ids(agent) == {pause.id}
    (refusal,) = answered(agent, {pause.id: {"cancelled": True, "customer_name": "x"}})
    assert "fill in" in refusal.text  # a cancel carries nothing else


def test_the_schema_shown_to_the_client_is_the_plain_answer_not_the_cancel_alternative():
    agent = scripted_agent(ASK_CALL)
    schema = raw_turn(agent, "customer details")[-1].response_schema
    assert "anyOf" not in schema and "oneOf" not in schema
    assert schema["required"] == ["customer_name"]  # a cancel is a status, not part of the answer


def test_over_ag_ui_a_cancelled_resume_ends_the_pause_and_the_model_carries_on():
    agent = scripted_agent(ASK_CALL, AIMessage(content="Understood, no customer then."), AIMessage(content="Hi again."))
    run = ag_ui_client(agent)
    (pause,) = run("r1")[-1]["outcome"]["interrupts"]
    after = run("r2", [{"interruptId": pause["id"], "status": "cancelled"}])
    assert after[-1]["type"] == "RUN_FINISHED" and "outcome" not in after[-1]
    assert "no customer then" in "".join(e.get("delta", "") for e in after)
    assert pending_ids(agent, "rt2") == set()
    assert run("r3", text="hello again")[-1]["type"] == "RUN_FINISHED"  # the thread is free for a new question


def test_over_ag_ui_a_run_with_no_resume_while_a_question_is_open_skips_it_and_answers_the_text():
    agent = scripted_agent(ASK_CALL, AIMessage(content="Understood, no customer then."), AIMessage(content="Hello there."))
    run = ag_ui_client(agent)
    run("r1")
    after = run("r2", text="never mind, hello")  # the page sends the typed text as an ordinary run
    assert after[-1]["type"] == "RUN_FINISHED" and "outcome" not in after[-1]
    assert [e["type"] for e in after].count("TEXT_MESSAGE_START") == 2  # the reply to the skip, then the answer
    said = "".join(e.get("delta", "") for e in after)
    assert "no customer then" in said and "Hello there." in said
    assert pending_ids(agent, "rt2") == set()


# --- the Skip button's click, when it arrives as a message ---------------------------------------------

def skip_click(surface="ask-x"):
    return json.dumps({"version": "1.0", "action": {"name": CANCEL_EVENT, "surfaceId": surface}})


def test_the_skip_click_cancels_the_open_question_and_the_run_carries_on():
    agent = scripted_agent(ASK_CALL, AIMessage(content="Understood, no customer then."))
    turn(agent, "customer details")
    assert turn(agent, skip_click()) == [TextEvent("Understood, no customer then.")]
    (result,) = tool_results(agent)
    assert result["cancelled"] is True and pending_ids(agent) == set()


def test_the_skip_click_cancels_every_open_question():
    agent = scripted_agent(two_asks(), AIMessage(content="Fine."))
    turn(agent, "two customers")
    assert turn(agent, skip_click()) == [TextEvent("Fine.")]
    assert len(tool_results(agent)) == 2 and all(r.get("cancelled") for r in tool_results(agent))


def test_a_skip_click_with_nothing_waiting_is_just_a_user_message():
    agent = scripted_agent(AIMessage(content="Hello."))
    assert turn(agent, skip_click()) == [TextEvent("Hello.")]


def test_each_interrupt_names_the_surface_of_its_form():
    agent = scripted_agent(two_asks(), AIMessage(content="done"))
    events = raw_turn(agent, "two customers")
    forms = [e.message["createSurface"]["surfaceId"] for e in events if isinstance(e, A2uiEvent)]
    pauses = [e for e in events if isinstance(e, InterruptEvent)]
    assert len(forms) == 2 and len(pauses) == 2
    assert sorted(p.surface_id for p in pauses) == sorted(forms)  # so a page can tell which form is which
