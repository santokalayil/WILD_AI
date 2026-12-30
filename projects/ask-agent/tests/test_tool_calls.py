"""Tool calls: the agent tells the page which tool each call used, with what and what it gave back, and which run
(the main agent or a sub-agent) made it. The page's tool-call list is made of these. They can be turned off, and the
results alone can be turned off, in widgets.toml."""

import json

from langchain_core.messages import AIMessageChunk, ToolMessage
from support import demo_bundle
from test_ag_ui import Scripted, events, post, run_input

from ask_agent.port import SubagentStarted, TextDelta, ToolCall, ToolResult
from ask_agent.progress import labels_of
from ask_agent.stream import MAX_ARGS, MAX_RESULT, TurnStream
from ask_agent.widgets import WidgetConfig

LABELS = labels_of(demo_bundle().tools)
RUN = "tools:r1"


def starts(task_id, name, args, call_id, ns=()):
    """LangGraph starts a tools step for each call before the tool runs; its input is the call."""
    return {"type": "tasks", "ns": ns, "data": {"id": task_id, "name": "tools", "input": [{"name": name, "args": args, "id": call_id, "type": "tool_call"}]}}


def gave(call_id, content, name="get_sales", artifact=None, status="success", ns=()):
    message = ToolMessage(content=content, tool_call_id=call_id, name=name, artifact=artifact, status=status)
    return {"type": "updates", "ns": ns, "data": {"tools": {"messages": [message]}}}


def first_words(ns, name="sales-analyst"):
    chunk = AIMessageChunk(content="hi", id="x")
    return {"type": "messages", "ns": ns, "data": (chunk, {"lc_agent_name": name})}


def run(parts, **options):
    stream = TurnStream(labels=LABELS, **options)
    out = []
    for part in parts:
        out += stream.feed(part)
    return out + stream.finish()


def of(found, kind):
    return [e for e in found if isinstance(e, kind)]


# -- the stream reader ---------------------------------------------------------------------------------------


def test_a_call_is_reported_with_its_tool_its_arguments_and_its_id():
    found = of(run([starts("t1", "get_sales", {"customer_name": "Sajan"}, "call_a")]), ToolCall)
    assert found == [ToolCall("call_a", "get_sales", json.dumps({"customer_name": "Sajan"}))]


def test_parallel_calls_are_each_reported_once_in_order():
    parts = [starts("t1", "get_sales", {"customer_name": "Sajan"}, "call_a"), starts("t2", "get_sales", {"customer_name": "kunjumon"}, "call_b")]
    assert [e.id for e in of(run(parts), ToolCall)] == ["call_a", "call_b"]


def test_the_same_call_seen_twice_is_reported_once():
    part = starts("t1", "get_sales", {"customer_name": "Sajan"}, "call_a")
    assert len(of(run([part, part]), ToolCall)) == 1


def test_a_call_made_inside_a_sub_agent_carries_its_run_once_the_run_is_announced():
    parts = [first_words((RUN,)), starts("t9", "get_sales", {"customer_name": "Sajan"}, "call_a", ns=(RUN,))]
    found = run(parts)
    assert of(found, SubagentStarted) and of(found, ToolCall)[0].run == RUN


def test_a_call_from_a_run_not_announced_yet_is_the_main_agents():
    assert of(run([starts("t9", "get_sales", {}, "call_a", ns=(RUN,))]), ToolCall)[0].run is None


def test_a_step_input_that_is_not_a_call_is_ignored():
    odd = {"type": "tasks", "ns": (), "data": {"id": "t1", "name": "tools", "input": {"messages": []}}}
    assert of(run([odd]), ToolCall) == []


def test_long_arguments_are_cut_and_say_so():
    found = of(run([starts("t1", "get_sales", {"customer_name": "x" * 5000}, "call_a")]), ToolCall)[0]
    assert len(found.args) <= MAX_ARGS and found.args.endswith("…")


def test_what_a_tool_gave_back_is_reported_with_the_call_it_belongs_to():
    found = of(run([gave("call_a", "Sajan: 120, 90, 150")]), ToolResult)
    assert found == [ToolResult("call_a", "Sajan: 120, 90, 150")]


def test_a_result_made_inside_a_sub_agent_carries_its_run():
    parts = [first_words((RUN,)), gave("call_a", "ok", ns=(RUN,))]
    assert of(run(parts), ToolResult)[0].run == RUN


def test_a_result_that_is_a_list_of_text_blocks_is_joined_into_text():
    found = of(run([gave("call_a", [{"type": "text", "text": "one "}, {"type": "text", "text": "two"}])]), ToolResult)
    assert found[0].content == "one two"


def test_an_empty_result_is_still_reported_so_the_call_can_be_closed():
    assert of(run([gave("call_a", "")]), ToolResult) == [ToolResult("call_a", "")]


def test_a_failed_call_reports_what_the_tool_said():
    found = of(run([gave("call_a", "customer not found", status="error")]), ToolResult)
    assert found[0].content == "customer not found"


def test_a_long_result_is_cut_and_says_so():
    found = of(run([gave("call_a", "y" * 9000)]), ToolResult)[0]
    assert len(found.content) <= MAX_RESULT and found.content.endswith("…")


def test_a_result_that_a_widget_shows_is_not_repeated_as_text():
    chart = {"a2ui": {"version": "1.0", "createSurface": {"surfaceId": "s1"}}}
    assert of(run([gave("call_a", "drawn", artifact=chart)]), ToolResult) == []


def test_with_calls_off_nothing_about_calls_is_sent():
    parts = [starts("t1", "get_sales", {}, "call_a"), gave("call_a", "ok")]
    found = run(parts, tool_calls=False)
    assert of(found, ToolCall) == [] and of(found, ToolResult) == []


def test_with_results_off_the_calls_still_are():
    parts = [starts("t1", "get_sales", {}, "call_a"), gave("call_a", "secret figures")]
    found = run(parts, tool_results=False)
    assert len(of(found, ToolCall)) == 1 and of(found, ToolResult) == []


def test_both_are_on_by_default():
    parts = [starts("t1", "get_sales", {}, "call_a"), gave("call_a", "ok")]
    found = run(parts)
    assert of(found, ToolCall) and of(found, ToolResult)


def test_the_sub_agent_question_is_still_remembered_when_calls_are_off():
    ask = starts("r1", "task", {"subagent_type": "sales-analyst", "description": "Sajan"}, "call_a")
    started = of(run([ask, first_words((RUN,))], tool_calls=False), SubagentStarted)
    assert started[0].task == "Sajan"


# -- the config ----------------------------------------------------------------------------------------------


def test_the_switches_default_to_on():
    assert WidgetConfig().tool_calls is True and WidgetConfig().tool_results is True


def test_the_shipped_file_says_both_are_on():
    from ask_agent.widgets import load_widget_config

    config = load_widget_config()
    assert config.tool_calls is True and config.tool_results is True


# -- AG-UI ---------------------------------------------------------------------------------------------------


def of_type(response, *kinds):
    return [e for e in events(response) if e["type"] in kinds]


def test_a_call_becomes_start_args_and_end_together():
    response = post(Scripted([ToolCall("call_a", "get_sales", '{"customer_name": "Sajan"}')]), run_input())
    got = of_type(response, "TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END")
    assert [e["type"] for e in got] == ["TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END"]
    assert {e["toolCallId"] for e in got} == {"call_a"}
    assert got[0]["toolCallName"] == "get_sales"
    assert got[1]["delta"] == '{"customer_name": "Sajan"}'


def test_a_result_becomes_a_tool_call_result_for_that_call():
    response = post(Scripted([ToolCall("call_a", "get_sales", "{}"), ToolResult("call_a", "Sajan: 120")]), run_input())
    result = of_type(response, "TOOL_CALL_RESULT")[0]
    assert (result["toolCallId"], result["content"]) == ("call_a", "Sajan: 120")
    assert result["messageId"]


def test_a_call_of_a_sub_agent_carries_its_run_on_every_event():
    script = [SubagentStarted(RUN, "sales-analyst"), ToolCall("call_a", "get_sales", "{}", RUN), ToolResult("call_a", "ok", RUN)]
    got = of_type(post(Scripted(script), run_input()), "TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END", "TOOL_CALL_RESULT")
    assert len(got) == 4 and {e.get("subagentRunId") for e in got} == {RUN}


def test_a_call_of_the_main_agent_carries_no_run():
    got = of_type(post(Scripted([ToolCall("call_a", "get_sales", "{}")]), run_input()), "TOOL_CALL_START")
    assert got[0].get("subagentRunId") is None


def test_a_call_does_not_end_the_message_a_writer_has_open():
    script = [TextDelta("a", "one "), ToolCall("call_a", "get_sales", "{}"), TextDelta("a", "two")]
    response = post(Scripted(script), run_input())
    assert [e["type"] for e in events(response)].count("TEXT_MESSAGE_START") == 1
