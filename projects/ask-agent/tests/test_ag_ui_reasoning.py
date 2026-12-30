"""The model's reasoning summary leaves as AG-UI's reasoning events, one block per reasoning id."""

from test_ag_ui import Scripted, events, post, run_input, types

from ask_agent.port import ReasoningDelta, StatusEvent, TextDelta

BLOCK = ["REASONING_START", "REASONING_MESSAGE_START", "REASONING_MESSAGE_CONTENT", "REASONING_MESSAGE_END", "REASONING_END"]


def only(response, *kinds):
    return [e for e in events(response) if e["type"] in kinds]


def test_a_reasoning_block_opens_streams_and_closes_before_the_answer():
    response = post(Scripted([ReasoningDelta("r1", "Compare "), ReasoningDelta("r1", "the months."), TextDelta("m1", "Done.")]), run_input())
    assert types(response) == [
        "RUN_STARTED",
        "REASONING_START",
        "REASONING_MESSAGE_START",
        "REASONING_MESSAGE_CONTENT",
        "REASONING_MESSAGE_CONTENT",
        "REASONING_MESSAGE_END",
        "REASONING_END",
        "TEXT_MESSAGE_START",
        "TEXT_MESSAGE_CONTENT",
        "TEXT_MESSAGE_END",
        "RUN_FINISHED",
    ]


def test_the_pieces_share_one_message_id_and_arrive_in_order():
    response = post(Scripted([ReasoningDelta("r1", "Compare "), ReasoningDelta("r1", "the months.")]), run_input())
    ids = {e["messageId"] for e in only(response, *BLOCK)}
    assert len(ids) == 1
    assert [e["delta"] for e in only(response, "REASONING_MESSAGE_CONTENT")] == ["Compare ", "the months."]
    assert only(response, "REASONING_MESSAGE_START")[0]["role"] == "reasoning"


def test_a_new_reasoning_id_is_a_new_block():
    response = post(Scripted([ReasoningDelta("r1", "one"), ReasoningDelta("r2", "two")]), run_input())
    assert types(response).count("REASONING_START") == 2 and types(response).count("REASONING_END") == 2
    assert len({e["messageId"] for e in only(response, "REASONING_START")}) == 2


def test_a_block_is_closed_when_the_run_finishes_with_nothing_after_it():
    assert types(post(Scripted([ReasoningDelta("r1", "thinking")]), run_input()))[-3:] == ["REASONING_MESSAGE_END", "REASONING_END", "RUN_FINISHED"]


def test_a_status_line_closes_the_block_so_blocks_never_interleave_with_other_events():
    response = post(Scripted([ReasoningDelta("r1", "a"), StatusEvent("Drawing a chart…"), ReasoningDelta("r1", "b")]), run_input())
    assert types(response).count("REASONING_START") == 2  # the same id after another event is a new block


def test_a_failed_run_closes_the_block_before_the_error():
    response = post(Scripted([ReasoningDelta("r1", "thinking")], fail=True), run_input())
    names = types(response)
    assert names.index("REASONING_END") < names.index("RUN_ERROR")
    assert "secret detail" not in response.text


def test_an_empty_piece_opens_nothing():
    assert "REASONING_START" not in types(post(Scripted([ReasoningDelta("r1", "")]), run_input()))
