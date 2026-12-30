"""Progress lines that are not hard-coded in the stream reader: a tool carries its own label, the line can
show a detail taken from the arguments while they are still being written, and a tool can report its own
progress while it runs (a config switch turns that off)."""

import asyncio

import pytest
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.tools import tool
from support import call, demo_bundle, spy

from ask_agent.port import StatusEvent
from ask_agent.progress import ToolLabel, detail_from_args, labeled, labels_of, report_progress
from ask_agent.san_agent import SanAgent, build_agent
from ask_agent.stream import AFTER_TOOLS, THINKING, TurnStream, status_for
from ask_agent.widgets import WidgetConfig, load_widget_config

TOOLS = demo_bundle().tools  # the demo bundle's tools: shared features plus its own
LABELS = labels_of(TOOLS)


# --- 1. a tool carries its own label -----------------------------------------------------


def test_a_tool_can_carry_its_own_label_and_the_detail_argument():
    @labeled("Checking stock", detail="item")
    @tool
    def stock(item: str) -> str:
        """Look up stock."""
        return "ok"

    assert labels_of([stock]) == {"stock": ToolLabel("Checking stock", "item")}


def test_a_tool_without_a_label_is_left_out_and_gets_the_plain_fallback():
    @tool
    def plain(x: str) -> str:
        """Plain."""
        return x

    assert labels_of([plain]) == {}
    assert status_for("plain", {}) == "Using plain…"
    assert status_for("some_new_tool") == "Using some_new_tool…"


def test_the_label_text_is_the_line_and_a_detail_is_added_after_a_colon():
    labels = {"t": ToolLabel("Drawing a chart", "title")}
    assert status_for("t", labels) == "Drawing a chart…"
    assert status_for("t", labels, "Sajan sales") == "Drawing a chart: Sajan sales…"


def test_every_tool_of_the_agent_has_a_label():
    assert {t.name for t in TOOLS} == set(LABELS)


# --- 2. a detail from the arguments while they are still being written ---------------------


def test_a_detail_is_used_only_once_its_string_is_complete():
    assert detail_from_args('{"title": "Saj', "title") is None  # half a word
    assert detail_from_args('{"title": "Sajan sales", "chart_t', "title") == "Sajan sales"
    assert detail_from_args('{"title": "Sajan sales"}', "title") == "Sajan sales"
    assert detail_from_args({"title": "Sajan sales"}, "title") == "Sajan sales"


def test_a_detail_that_is_missing_or_not_text_is_none():
    assert detail_from_args("", "title") is None
    assert detail_from_args('{"other": "x"}', "title") is None
    assert detail_from_args('{"title": 5}', "title") is None
    assert detail_from_args({"title": ""}, "title") is None
    assert detail_from_args(None, "title") is None


def test_a_detail_with_escapes_is_decoded_and_a_long_one_is_cut():
    assert detail_from_args('{"title": "Sajan \\"best\\" month"}', "title") == 'Sajan "best" month'
    long = detail_from_args('{"title": "' + "x" * 200 + '"}', "title")
    assert long is not None and len(long) <= 60 and long.endswith("…")


def chunk(index=0, name=None, args="", call_id=None, mid="m1"):
    return {
        "type": "messages",
        "ns": (),
        "data": (AIMessageChunk(content="", id=mid, tool_call_chunks=[{"name": name, "args": args, "id": call_id, "index": index}]), {}),
    }


def lines(events):
    return [e.text for e in events if isinstance(e, StatusEvent)]


def test_a_call_with_a_detail_is_one_line_shown_once_the_detail_is_known():
    stream = TurnStream(labels=LABELS)
    out = []
    out += stream.feed(chunk(name="show_chart", args="", call_id="c1"))
    assert lines(out) == []  # the name alone would be a line that then has to change, so it waits for the detail
    out += stream.feed(chunk(args='{"title": "Sajan'))
    assert lines(out) == []
    out += stream.feed(chunk(args=' sales", "chart_type": "bar", '))
    out += stream.feed(chunk(args='"x_key": "month", "data": [{"month"'))
    assert lines(out) == ["Drawing a chart: Sajan sales…"]  # one line for the call, not on every piece


def test_a_call_whose_detail_never_arrives_is_announced_plain_when_the_tools_step_starts():
    stream = TurnStream(labels=LABELS)
    assert lines(stream.feed(chunk(name="show_chart", args='{"chart_type": "bar"}', call_id="c1"))) == []
    assert lines(stream.feed({"type": "tasks", "ns": (), "data": {"name": "tools", "input": []}})) == ["Drawing a chart…"]
    assert lines(stream.finish()) == []  # not announced twice


def test_a_call_whose_detail_never_arrives_is_announced_plain_when_the_turn_ends():
    stream = TurnStream(labels=LABELS)
    stream.feed(chunk(name="show_chart", args="", call_id="c1"))
    assert lines(stream.finish()) == ["Drawing a chart…"]


def test_a_call_with_no_detail_in_its_label_is_announced_at_once():
    stream = TurnStream(labels=LABELS)
    assert lines(stream.feed(chunk(name="plain_tool", args="", call_id="c1"))) == ["Using plain_tool…"]  # no label at all
    assert lines(stream.feed(chunk(args="{}"))) == []


class Clock:
    """A clock the test moves by hand."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_a_call_still_waiting_for_its_detail_after_a_while_is_announced_plain():
    clock = Clock()
    stream = TurnStream(labels=LABELS, clock=clock, patience=1.5)
    assert lines(stream.feed(chunk(name="show_chart", args="", call_id="c1"))) == []
    clock.now = 1.0
    assert lines(stream.feed(chunk(args='{"rows": [{"month"'))) == []  # not long enough yet
    clock.now = 1.6
    assert lines(stream.feed(chunk(args=': "Jan"}'))) == ["Drawing a chart…"]  # the wait is long: say what is happening
    clock.now = 2.0
    assert lines(stream.feed(chunk(args='], "title": "Sajan sales"}'))) == []  # one line per call, even now the detail is known


def test_a_detail_that_arrives_in_time_is_the_one_line_with_the_detail():
    clock = Clock()
    stream = TurnStream(labels=LABELS, clock=clock, patience=1.5)
    stream.feed(chunk(name="show_chart", args="", call_id="c1"))
    clock.now = 1.4
    assert lines(stream.feed(chunk(args='{"title": "Sajan sales"'))) == ["Drawing a chart: Sajan sales…"]
    clock.now = 3.0
    assert lines(stream.feed(chunk(args=', "chart_type": "bar"}'))) == []


def test_only_the_calls_that_have_waited_long_enough_are_announced_plain():
    clock = Clock()
    stream = TurnStream(labels=LABELS, clock=clock, patience=1.5)
    stream.feed(chunk(0, "show_chart", "", "c1"))
    clock.now = 1.0
    stream.feed(chunk(1, "show_chart", "", "c2"))
    clock.now = 1.6
    assert lines(stream.feed(chunk(1, args='{"rows"'))) == ["Drawing a chart…"]  # the first call, 1.6s old; the second is 0.6s old


@pytest.mark.parametrize("agent", ["shouter", "sales-analyst", "anything-else"])
def test_any_sub_agent_is_one_line_naming_it(agent):
    labels = {"task": ToolLabel("Asking a sub-agent", "subagent_type")}  # what the loader adds to every bundle with sub-agents
    stream = TurnStream(labels=labels)
    out = stream.feed(chunk(name="task", args="", call_id="c1"))
    out += stream.feed(chunk(args='{"description": "do it", "subagent_type": "%s"}' % agent))
    assert lines(out) == [f"Asking a sub-agent: {agent}…"]


def test_a_call_that_arrives_whole_is_announced_once_with_its_detail():
    stream = TurnStream(labels=LABELS)
    out = stream.feed(chunk(name="show_chart", args='{"title": "Sajan sales"}', call_id="c1"))
    assert lines(out) == ["Drawing a chart: Sajan sales…"]


def test_a_message_that_is_not_streamed_gets_its_detail_too():
    stream = TurnStream(labels=LABELS)
    whole = AIMessage(content="", id="m9", tool_calls=[{"name": "get_sales", "args": {"customer_name": "Sajan"}, "id": "c9"}])
    assert lines(stream.feed({"type": "messages", "ns": (), "data": (whole, {})})) == ["Reading the sales figures: Sajan…"]


def test_each_parallel_call_keeps_its_own_arguments():
    stream = TurnStream(labels=LABELS)
    out = []
    out += stream.feed(chunk(0, "show_chart", '{"title": "Bars"', "c1"))
    out += stream.feed(chunk(1, "show_chart", '{"title": "Lines"', "c2"))
    out += stream.feed(chunk(0, args=', "chart_type": "bar"}'))  # nothing new to say about the first call
    assert lines(out) == ["Drawing a chart: Bars…", "Drawing a chart: Lines…"]


# --- 3. a tool reports its own progress while it runs ---------------------------------------


def custom(data):
    return {"type": "custom", "ns": (), "data": data}


def test_a_progress_report_from_a_tool_becomes_a_status_line():
    out = TurnStream(labels=LABELS).feed(custom({"progress": "Found 6 months of sales"}))
    assert out == [StatusEvent("Found 6 months of sales")]


def test_other_custom_data_is_ignored():
    stream = TurnStream(labels=LABELS)
    assert stream.feed(custom({"something": "else"})) == []
    assert stream.feed(custom("just text")) == []
    assert stream.feed(custom({"progress": "   "})) == []
    assert stream.feed(custom({"progress": 5})) == []


def test_progress_reports_are_dropped_when_progress_is_off():
    assert TurnStream(labels=LABELS, progress=False).feed(custom({"progress": "Found 6 months"})) == []


def test_reporting_outside_a_graph_does_nothing_and_does_not_fail():
    report_progress("nobody is listening")


def test_a_tool_called_directly_still_works_when_nobody_listens_for_its_progress():
    from support import demo_tool

    get_sales = demo_tool("get_sales")
    assert "Jan" in get_sales.invoke({"customer_name": "Sajan"})


def events_of(*replies, widgets=None, message="hi"):
    agent = SanAgent(build_agent(spy(*replies)), user_name="Test User", widgets=widgets)

    async def go():
        return [e async for e in agent.run_turn("s1", message)]

    return asyncio.run(go())


def test_a_tool_that_reports_progress_shows_it_by_default():
    events = events_of(call("get_sales", customer_name="Sajan"), AIMessage(content="ok"))
    assert "Found 6 months of sales for Sajan" in lines(events)
    # the order: thinking, the tool chosen (with who it is for), what the tool said, then the step after the tool
    assert lines(events) == [THINKING, "Reading the sales figures: Sajan…", "Found 6 months of sales for Sajan", AFTER_TOOLS]


def test_the_config_switch_turns_the_tools_progress_off():
    events = events_of(call("get_sales", customer_name="Sajan"), AIMessage(content="ok"), widgets=WidgetConfig(tool_progress=False))
    assert lines(events) == [THINKING, "Reading the sales figures: Sajan…", AFTER_TOOLS]


def test_progress_is_on_in_the_shipped_config_and_in_the_defaults():
    assert WidgetConfig().tool_progress is True
    assert load_widget_config().tool_progress is True


def test_the_config_file_can_turn_it_off(tmp_path):
    path = tmp_path / "w.toml"
    path.write_text("tool_progress = false\n")
    assert load_widget_config(path).tool_progress is False


def test_a_widget_tool_shows_its_title_as_soon_as_the_call_is_made():
    chart = call("show_chart", title="Sajan sales", chart_type="line", x_key="m", series=[{"key": "s", "label": "S"}],
                 data=[{"m": "Jan", "s": 1}])
    assert lines(events_of(chart)) == [THINKING, "Drawing a chart: Sajan sales…"]


def test_the_switch_decides_whether_the_custom_stream_is_asked_for_at_all():
    on = SanAgent(build_agent(spy(AIMessage(content="x"))), user_name="T")
    off = SanAgent(build_agent(spy(AIMessage(content="x"))), user_name="T", widgets=WidgetConfig(tool_progress=False))
    assert "custom" in on._stream_modes()
    assert "custom" not in off._stream_modes()
    assert {"messages", "updates", "tasks"} <= set(off._stream_modes())  # the rest is untouched
