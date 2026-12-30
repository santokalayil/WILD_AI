"""A turn streams: words as the model writes them, a status line while a tool runs, and each
widget as soon as its tool is done. No API calls: a scripted model plays the replies."""

import asyncio

from langchain_core.messages import AIMessage
from support import call, spy

from ask_agent.port import A2uiEvent, StatusEvent, TextDelta
from ask_agent.san_agent import SanAgent, build_agent
from ask_agent.progress import labels_of
from support import demo_bundle
from ask_agent.stream import AFTER_TOOLS, THINKING, TurnStream, status_for

LABELS = labels_of(demo_bundle().tools)
CUSTOMER_LINE = status_for("get_customer_details", LABELS, "Sajan")  # the line announcing the lookup for Sajan

FORM = """Which customer?

<a2ui>
surface("good1")
$/form/name = ""
field = TextField("Name", $/form/name, "Type a name", "shortText")
label = Text("Go")
submit = Button(label, "primary", Event("submit_name", {name: $/form/name}))
root = Card(Column([field, submit]))
</a2ui>"""

NO_VALUE = FORM.replace("{name: $/form/name}", "{}").replace("good1", "bad1")


def events_of(*replies, message="hi", session="s1"):
    agent = SanAgent(build_agent(spy(*replies)), user_name="Test User")

    async def go():
        return [e async for e in agent.run_turn(session, message)]

    return asyncio.run(go())


def deltas(events):
    return [e for e in events if isinstance(e, TextDelta)]


def shown(events):
    return "".join(e.text for e in deltas(events))


def test_a_reply_arrives_in_pieces_that_share_one_id():
    events = events_of(AIMessage(content="one two three"))
    assert len(deltas(events)) > 1
    assert shown(events) == "one two three"
    assert len({d.id for d in deltas(events)}) == 1


def test_each_message_of_a_turn_has_its_own_id():
    events = events_of(
        AIMessage(content="Let me look.", tool_calls=call("get_customer_details", customer_name="Sajan").tool_calls),
        AIMessage(content="Found him."),
    )
    ids = [d.id for d in deltas(events)]
    assert len(set(ids)) == 2
    assert shown(events) == "Let me look.Found him."


def statuses(events):
    return [e.text for e in events if isinstance(e, StatusEvent)]


def test_a_tool_call_is_announced_before_the_answer():
    events = events_of(call("get_customer_details", customer_name="Sajan"), AIMessage(content="Found him."))
    assert CUSTOMER_LINE in statuses(events)
    announced = events.index(StatusEvent(CUSTOMER_LINE))
    assert announced < events.index(deltas(events)[0])


def test_a_tool_is_announced_once_even_though_its_arguments_arrive_in_pieces():
    events = events_of(call("get_customer_details", customer_name="Sajan"), AIMessage(content="ok"))
    assert statuses(events).count(CUSTOMER_LINE) == 1


def test_the_turn_says_what_the_model_is_doing_each_time_it_starts_a_step():
    events = events_of(call("get_customer_details", customer_name="Sajan"), AIMessage(content="Found him."))
    # thinking, then the tool it chose, then the step after the tool (not a stale tool line, and not the same
    # "Thinking…" again: the page keeps finished steps in a list, and two of them would read as a repeat)
    assert statuses(events) == [THINKING, CUSTOMER_LINE, AFTER_TOOLS]
    assert events[0] == StatusEvent(THINKING)  # the very first thing the page hears


def model_step():
    return {"type": "tasks", "ns": (), "data": {"name": "model", "input": {}}}


def tools_step():
    return {"type": "tasks", "ns": (), "data": {"name": "tools", "input": []}}


def test_a_model_step_after_a_tools_step_has_its_own_line():
    reader = TurnStream()
    assert reader.feed(model_step()) == [StatusEvent(THINKING)]
    assert reader.feed(tools_step()) == []  # the tools step has its own lines, from the tool calls
    assert reader.feed(model_step()) == [StatusEvent(AFTER_TOOLS)]
    assert reader.feed(model_step()) == [StatusEvent(AFTER_TOOLS)]  # and it stays that way for the rest of the turn


def test_a_new_turn_starts_at_thinking_again():
    reader = TurnStream()
    reader.feed(tools_step())
    assert TurnStream().feed(model_step()) == [StatusEvent(THINKING)]  # a retry or a resume has a reader of its own


def test_a_finished_step_says_nothing():
    finished = {"type": "tasks", "ns": (), "data": {"name": "model", "result": {}}}  # a finished task has a result, not an input
    assert TurnStream().feed(finished) == []


def test_no_thinking_line_is_left_hanging_after_the_widgets_end_the_turn():
    chart = call("show_chart", title="t", chart_type="line", x_key="m", series=[{"key": "s", "label": "S"}],
                 data=[{"m": "Jan", "s": 1}])
    events = events_of(chart)
    assert statuses(events) == [THINKING, status_for("show_chart", LABELS, "t")]
    assert isinstance(events[-1], A2uiEvent)  # nothing, not even a status, after the widget


def test_an_unknown_tool_still_gets_a_plain_status():
    assert status_for("some_new_tool") == "Using some_new_tool…"


def test_a_model_written_form_is_held_back_from_the_text_and_sent_after_it():
    events = events_of(AIMessage(content=FORM))
    assert shown(events).strip() == "Which customer?"
    assert "<a2ui" not in shown(events) and "surface(" not in shown(events)
    assert isinstance(events[-1], A2uiEvent)
    assert events[-1].message["createSurface"]["surfaceId"] == "good1"


def test_a_form_that_cannot_work_is_never_sent_and_its_retry_does_not_repeat_the_text():
    events = events_of(AIMessage(content=NO_VALUE), AIMessage(content=FORM))
    assert shown(events).strip() == "Which customer?"  # said once, not twice
    sent = [e for e in events if isinstance(e, A2uiEvent)]
    assert [e.message["createSurface"]["surfaceId"] for e in sent] == ["good1"]


def test_a_chart_is_drawn_as_soon_as_its_tool_is_done():
    chart = call("show_chart", title="t", chart_type="line", x_key="m", series=[{"key": "s", "label": "S"}],
                 data=[{"m": "Jan", "s": 1}])
    said = AIMessage(content="Here it is.", tool_calls=chart.tool_calls)
    events = events_of(said)
    kinds = [type(e).__name__ for e in events]
    assert kinds.index("A2uiEvent") > max(i for i, k in enumerate(kinds) if k == "TextDelta")
    assert sum(isinstance(e, A2uiEvent) for e in events) == 1  # and not again at the end


def test_widgets_that_finish_in_any_order_reach_the_page_in_the_order_they_were_asked_for():
    from ask_agent.stream import TurnStream
    from langchain_core.messages import AIMessageChunk, ToolMessage

    stream = TurnStream()
    asked = AIMessageChunk(
        content="", id="m1",
        tool_call_chunks=[
            {"name": "show_table", "args": "{}", "id": "first", "index": 0},
            {"name": "show_stats", "args": "{}", "id": "second", "index": 1},
        ],
    )
    stream.feed({"type": "messages", "ns": (), "data": (asked, {})})

    def finished(call_id, marker):
        message = ToolMessage("drawn", tool_call_id=call_id, artifact={"a2ui": {"marker": marker}})
        return stream.feed({"type": "updates", "ns": (), "data": {"tools": {"messages": [message]}}})

    assert finished("second", "stats") == []  # the table was asked for first, so the stats wait
    assert finished("first", "table") == [A2uiEvent({"marker": "table"}), A2uiEvent({"marker": "stats"})]


# --- a retry never takes words back -----------------------------------------------------

BLOCK_ONLY = FORM.split("\n\n", 1)[1]  # the form without the sentence before it


def test_the_retry_may_be_only_the_form_and_the_words_are_still_said_once():
    events = events_of(AIMessage(content=NO_VALUE), AIMessage(content=BLOCK_ONLY))
    assert shown(events).strip() == "Which customer?"
    sent = [e for e in events if isinstance(e, A2uiEvent)]
    assert [e.message["createSurface"]["surfaceId"] for e in sent] == ["good1"]


def test_the_model_is_told_the_user_already_read_the_words():
    from ask_agent.forms import retry_message

    text = retry_message(['surface "f1": nope'])
    assert "already read" in text and "only the corrected form" in text


def test_a_form_tool_call_that_cannot_work_goes_back_to_the_model_and_never_to_the_page():
    broken = call("ask_user", title="Which customer?", fields=[])
    events = events_of(broken, AIMessage(content="Sorry, let me ask in words: which customer?"))
    assert not any(isinstance(e, A2uiEvent) for e in events)
    assert "which customer?" in shown(events)
