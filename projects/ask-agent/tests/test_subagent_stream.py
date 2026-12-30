"""Who says what. A sub-agent's words, reasoning and steps are shown, each marked with the run that produced them, and
the page is told when a run starts and ends. The main agent's own have no run."""

from langchain_core.messages import AIMessageChunk
from support import demo_bundle

from ask_agent.port import ReasoningDelta, StatusEvent, SubagentFinished, SubagentStarted, TextDelta
from ask_agent.progress import labels_of
from ask_agent.stream import TurnStream

LABELS = labels_of(demo_bundle().tools)
RUN = "tools:r1"
OTHER = "tools:r2"


def piece(mid, text, ns=(), name=None, reasoning=None, calls=None):
    chunk = AIMessageChunk(
        content=text,
        id=mid,
        additional_kwargs={"reasoning_content": reasoning} if reasoning else {},
        tool_call_chunks=calls or [],
    )
    return {"type": "messages", "ns": ns, "data": (chunk, {"lc_agent_name": name} if name else {})}


def call(name, args, call_id):
    return [{"name": name, "args": args, "id": call_id, "index": 0}]


def run(parts):
    stream = TurnStream(labels=LABELS)
    events = []
    for part in parts:
        events += stream.feed(part)
    events += stream.finish()
    return events


def of(events, kind):
    return [e for e in events if isinstance(e, kind)]


def test_a_run_is_announced_once_with_the_name_the_stream_gives_it():
    events = run([piece("x", "one ", (RUN,), "sales-analyst"), piece("x", "two", (RUN,), "sales-analyst")])
    assert of(events, SubagentStarted) == [SubagentStarted(RUN, "sales-analyst", None)]


def test_the_announcement_comes_before_the_first_thing_the_run_says():
    events = run([piece("x", "hello", (RUN,), "sales-analyst")])
    assert isinstance(events[0], SubagentStarted)


def test_a_run_inside_a_run_names_its_parent():
    events = run([piece("x", "hi", ("tools:a", "tools:b"), "inner-helper")])
    assert of(events, SubagentStarted) == [SubagentStarted("tools:b", "inner-helper", "tools:a")]


def test_a_run_with_no_name_in_the_stream_is_called_sub_agent():
    assert of(run([piece("x", "hi", (RUN,))]), SubagentStarted)[0].name == "sub-agent"


def test_the_words_of_a_run_are_shown_and_say_which_run_wrote_them():
    events = run([piece("a", "Main says."), piece("x", "Analyst says.", (RUN,), "sales-analyst")])
    assert [(e.id, e.text, e.run) for e in of(events, TextDelta)] == [("a", "Main says.", None), ("x", "Analyst says.", RUN)]


def test_two_runs_writing_at_once_each_keep_their_own_words_whole():
    parts = [piece("x", "one ", (RUN,), "sales-analyst"), piece("y", "uno ", (OTHER,), "sales-analyst"), piece("x", "two", (RUN,), "sales-analyst"), piece("y", "dos", (OTHER,), "sales-analyst")]
    events = run(parts)
    said = {}
    for e in of(events, TextDelta):
        said[(e.id, e.run)] = said.get((e.id, e.run), "") + e.text
    assert said == {("x", RUN): "one two", ("y", OTHER): "uno dos"}
    assert [s.run for s in of(events, SubagentStarted)] == [RUN, OTHER]


def test_the_reasoning_of_a_run_says_which_run_wrote_it():
    events = run([piece("x", "", (RUN,), "sales-analyst", reasoning="Compare the months.")])
    assert of(events, ReasoningDelta) == [ReasoningDelta("x", "Compare the months.", RUN)]


def test_a_tool_call_of_a_run_is_a_tool_step_of_that_run_and_the_main_agents_has_no_run():
    events = run([
        piece("a", "", calls=call("get_customer_details", '{"customer_name": "Sajan"}', "c0")),
        piece("x", "", (RUN,), "sales-analyst", calls=call("get_sales", '{"customer_name": "Sajan"}', "c1")),
    ])
    lines = of(events, StatusEvent)
    assert [(s.run, s.kind) for s in lines] == [(None, "tool"), (RUN, "tool")]


def test_asking_a_sub_agent_is_a_step_of_its_own_kind():
    events = run([piece("a", "", calls=call("task", '{"subagent_type": "sales-analyst", "description": "x"}', "c0"))])
    assert of(events, StatusEvent)[0].kind == "subagent"


def test_what_a_tool_reports_about_itself_is_an_update_and_belongs_to_the_run_that_called_it():
    named = {"type": "custom", "ns": (RUN,), "data": {"progress": "Found 6 months of sales"}}
    main = {"type": "custom", "ns": (), "data": {"progress": "Listing"}}
    events = run([piece("x", "hi", (RUN,), "sales-analyst"), named, main])
    lines = of(events, StatusEvent)
    assert [(s.text, s.kind, s.run) for s in lines] == [("Found 6 months of sales", "update", RUN), ("Listing", "update", None)]


def test_a_model_step_of_a_run_is_a_model_step_line_of_that_run_once_the_run_has_a_name():
    started = {"type": "tasks", "ns": (RUN,), "data": {"id": "t1", "name": "model", "input": {}}}
    events = run([piece("x", "hi", (RUN,), "sales-analyst"), started])
    line = of(events, StatusEvent)[0]
    assert (line.kind, line.run) == ("model", RUN)


def test_the_end_of_the_turn_ends_every_run_after_their_words_are_out():
    events = run([piece("x", "hi", (RUN,), "sales-analyst"), piece("y", "yo", (OTHER,), "sales-analyst")])
    assert of(events, SubagentFinished) == [SubagentFinished(RUN), SubagentFinished(OTHER)]
    assert isinstance(events[-1], SubagentFinished)


def asked(task_id, description, call_id="call_1", name="task"):
    """The main agent's tools step for one call. LangGraph starts it before the sub-agent says anything, and the
    sub-agent's run id is `tools:<this step's id>`."""
    return {
        "type": "tasks",
        "ns": (),
        "data": {
            "id": task_id,
            "name": "tools",
            "input": [{"name": name, "args": {"subagent_type": "sales-analyst", "description": description}, "id": call_id, "type": "tool_call"}],
        },
    }


def test_a_run_says_which_call_asked_it_and_what_it_was_asked():
    events = run([asked("r1", "Sajan", "call_a"), piece("x", "hi", (RUN,), "sales-analyst")])
    assert of(events, SubagentStarted) == [SubagentStarted(RUN, "sales-analyst", None, call="call_a", task="Sajan")]


def test_parallel_runs_of_one_agent_each_keep_their_own_question():
    events = run([
        asked("r1", "Sajan", "call_a"),
        asked("r2", "kunjumon", "call_b"),
        piece("y", "two", (OTHER,), "sales-analyst"),
        piece("x", "one", (RUN,), "sales-analyst"),
    ])
    assert {e.run: (e.call, e.task) for e in of(events, SubagentStarted)} == {RUN: ("call_a", "Sajan"), OTHER: ("call_b", "kunjumon")}


def test_a_run_nobody_asked_about_has_no_question_and_does_not_fail():
    events = run([piece("x", "hi", (RUN,), "sales-analyst")])
    assert of(events, SubagentStarted) == [SubagentStarted(RUN, "sales-analyst", None)]


def test_only_a_sub_agent_call_is_remembered_not_any_other_tool():
    events = run([asked("r1", "Sajan", "call_a", name="get_customer_details"), piece("x", "hi", (RUN,), "sales-analyst")])
    assert of(events, SubagentStarted) == [SubagentStarted(RUN, "sales-analyst", None)]


def test_a_step_input_that_is_not_a_list_of_calls_is_ignored():
    odd = {"type": "tasks", "ns": (), "data": {"id": "r1", "name": "tools", "input": {"messages": []}}}
    events = run([odd, piece("x", "hi", (RUN,), "sales-analyst")])
    assert of(events, SubagentStarted) == [SubagentStarted(RUN, "sales-analyst", None)]


def test_a_very_long_question_is_cut_so_the_page_is_not_flooded():
    events = run([asked("r1", "word " * 300, "call_a"), piece("x", "hi", (RUN,), "sales-analyst")])
    task = of(events, SubagentStarted)[0].task
    assert task is not None and len(task) <= 300 and task.endswith("…")
