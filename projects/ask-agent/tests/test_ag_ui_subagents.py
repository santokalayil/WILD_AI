"""Who says what, in AG-UI: a sub-agent run is announced (SUBAGENT_STARTED), and everything it says, thinks or does
carries its run id. Writers can talk at the same time, so one writer's event never ends another writer's message."""

from test_ag_ui import Scripted, events, post, run_input, types

from ask_agent.port import ReasoningDelta, StatusEvent, SubagentFinished, SubagentStarted, TextDelta

RUN = "tools:r1"
OTHER = "tools:r2"


def of(response, *kinds):
    return [e for e in events(response) if e["type"] in kinds]


def run_of(script):
    return post(Scripted(script), run_input())


def test_a_run_is_announced_with_its_id_name_and_parent():
    response = run_of([SubagentStarted(RUN, "sales-analyst", "tools:p")])
    started = of(response, "SUBAGENT_STARTED")
    assert len(started) == 1
    assert (started[0]["subagentRunId"], started[0]["name"], started[0]["parentSubagentRunId"]) == (RUN, "sales-analyst", "tools:p")


def test_a_run_with_no_parent_sends_none():
    started = of(run_of([SubagentStarted(RUN, "sales-analyst")]), "SUBAGENT_STARTED")[0]
    assert started.get("parentSubagentRunId") is None


def test_the_words_of_a_run_carry_the_run_and_the_name_and_the_main_agents_do_not():
    response = run_of([TextDelta("a", "Main."), SubagentStarted(RUN, "sales-analyst"), TextDelta("x", "Analyst.", RUN)])
    starts = of(response, "TEXT_MESSAGE_START")
    assert [(s.get("subagentRunId"), s.get("name")) for s in starts] == [(None, None), (RUN, "sales-analyst")]
    for kind in ("TEXT_MESSAGE_CONTENT", "TEXT_MESSAGE_END"):
        assert [e.get("subagentRunId") for e in of(response, kind)] == [None, RUN]


def test_two_writers_at_once_each_stay_one_whole_message():
    response = run_of([
        TextDelta("a", "m1 "),
        SubagentStarted(RUN, "sales-analyst"),
        TextDelta("x", "x1 ", RUN),
        TextDelta("a", "m2"),
        TextDelta("x", "x2", RUN),
    ])
    assert types(response).count("TEXT_MESSAGE_START") == 2
    said = {}
    for e in of(response, "TEXT_MESSAGE_CONTENT"):
        said[e["messageId"]] = said.get(e["messageId"], "") + e["delta"]
    assert sorted(said.values()) == ["m1 m2", "x1 x2"]


def test_a_writers_next_message_ends_its_own_open_one_only():
    response = run_of([TextDelta("a", "one"), TextDelta("x", "two", RUN), TextDelta("a2", "three")])
    ends = [e["messageId"] for e in of(response, "TEXT_MESSAGE_END")]
    starts = [e["messageId"] for e in of(response, "TEXT_MESSAGE_START")]
    assert ends[0] == starts[0]  # the main agent's first message ended when its second began, not the analyst's
    assert len(ends) == 3


def test_the_reasoning_of_a_run_carries_the_run_through_every_event_of_the_block():
    response = run_of([ReasoningDelta("r", "a", RUN), TextDelta("m", "done")])
    block = of(response, "REASONING_START", "REASONING_MESSAGE_START", "REASONING_MESSAGE_CONTENT", "REASONING_MESSAGE_END", "REASONING_END")
    assert len(block) == 5 and {e.get("subagentRunId") for e in block} == {RUN}


def test_two_writers_reasoning_at_once_make_one_block_each_not_many_pieces():
    response = run_of([ReasoningDelta("r", "a "), ReasoningDelta("rx", "b ", RUN), ReasoningDelta("r", "c"), ReasoningDelta("rx", "d", RUN)])
    assert types(response).count("REASONING_START") == 2
    said = {}
    for e in of(response, "REASONING_MESSAGE_CONTENT"):
        said[e["messageId"]] = said.get(e["messageId"], "") + e["delta"]
    assert sorted(said.values()) == ["a c", "b d"]


def test_one_writers_text_closes_its_own_reasoning_but_not_another_writers():
    response = run_of([ReasoningDelta("r", "main thinks"), ReasoningDelta("rx", "analyst thinks", RUN), TextDelta("m", "Main says", None)])
    ends = of(response, "REASONING_END")
    main_end = next(i for i, e in enumerate(events(response)) if e["type"] == "REASONING_END" and e.get("subagentRunId") is None)
    first_text = next(i for i, e in enumerate(events(response)) if e["type"] == "TEXT_MESSAGE_START")
    assert main_end < first_text
    analyst_end = next(i for i, e in enumerate(events(response)) if e["type"] == "REASONING_END" and e.get("subagentRunId") == RUN)
    assert analyst_end > first_text and len(ends) == 2


def test_a_step_carries_its_kind_and_its_run():
    response = run_of([StatusEvent("Thinking…", "model"), SubagentStarted(RUN, "sales-analyst"), StatusEvent("Reading the sales figures…", "tool", RUN)])
    steps = of(response, "STEP_STARTED")
    assert [(s["stepName"], s["metadata"]["kind"], s.get("subagentRunId")) for s in steps] == [
        ("Thinking…", "model", None),
        ("Reading the sales figures…", "tool", RUN),
    ]


def test_a_step_of_one_writer_is_not_finished_by_a_step_of_another():
    response = run_of([StatusEvent("s1", "tool"), StatusEvent("t1", "tool", RUN), StatusEvent("s2", "tool")])
    order = [(e["type"], e["stepName"]) for e in of(response, "STEP_STARTED", "STEP_FINISHED")]
    assert order.index(("STEP_FINISHED", "s1")) < order.index(("STEP_STARTED", "s2"))
    assert order.index(("STEP_FINISHED", "t1")) > order.index(("STEP_STARTED", "s2"))  # only its own writer's next step ends it


def test_a_step_finish_names_the_run_of_its_step():
    response = run_of([StatusEvent("t1", "tool", RUN)])
    finished = of(response, "STEP_FINISHED")[0]
    assert finished.get("subagentRunId") == RUN


def test_a_finished_run_is_announced_finished():
    response = run_of([SubagentStarted(RUN, "sales-analyst"), SubagentFinished(RUN)])
    assert [e["subagentRunId"] for e in of(response, "SUBAGENT_FINISHED")] == [RUN]


def test_the_start_event_links_to_the_call_that_asked_and_carries_the_question():
    started = of(run_of([SubagentStarted(RUN, "sales-analyst", call="call_a", task="Sajan")]), "SUBAGENT_STARTED")[0]
    assert started["parentToolCallId"] == "call_a"
    assert started["metadata"] == {"task": "Sajan"}


def test_a_start_with_no_question_sends_no_link_and_no_metadata():
    started = of(run_of([SubagentStarted(RUN, "sales-analyst")]), "SUBAGENT_STARTED")[0]
    assert started.get("parentToolCallId") is None
    assert started.get("metadata") is None
