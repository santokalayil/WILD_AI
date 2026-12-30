"""Steps 1 and 2 of the move to AG-UI: a turn leaves as standard AG-UI events on POST /ag-ui.

Step 1 is the text. Step 2 adds the A2UI screens (as ACTIVITY_SNAPSHOT events) and the status lines (as steps)."""

import json

from fastapi.testclient import TestClient

from ask_agent.app import create_app
from ask_agent.port import A2uiEvent, Agent, InterruptEvent, StatusEvent, TextDelta, TextEvent, cancelled


class Scripted(Agent):
    def __init__(self, events=None, fail=False, pending=()):
        self.events = events or []
        self.fail = fail
        self.pending = set(pending)  # the questions this agent says are open, which the port checks a resume against
        self.calls = []
        self.capabilities = []
        self.answers = []

    async def open_questions(self, session_id):
        return set(self.pending)

    async def take_turn(self, session_id, message, renderer_capabilities=None, answers=None):
        self.calls.append((session_id, message))
        self.capabilities.append(renderer_capabilities)
        self.answers.append(answers)
        for event in self.events:
            yield event
        if self.fail:
            raise RuntimeError("secret detail that must not leak")


def run_input(text="hello", thread="t1", run="r1", messages=None, context=None):
    return {
        "threadId": thread,
        "runId": run,
        "state": {},
        "messages": messages if messages is not None else [{"id": "m1", "role": "user", "content": text}],
        "tools": [],
        "context": context or [],
        "forwardedProps": {},
    }


def post(agent, body):
    return TestClient(create_app(agent)).post("/ag-ui", json=body)


def events(response):
    """The AG-UI events in the response, as dicts."""
    out = []
    for block in response.text.replace("\r\n", "\n").strip().split("\n\n"):
        for line in block.split("\n"):
            if line.startswith("data: "):
                out.append(json.loads(line[len("data: "):]))
    return out


def types(response):
    return [e["type"] for e in events(response)]


def test_a_text_turn_is_one_run_with_one_message():
    response = post(Scripted([TextEvent("hi")]), run_input())
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert types(response) == [
        "RUN_STARTED",
        "TEXT_MESSAGE_START",
        "TEXT_MESSAGE_CONTENT",
        "TEXT_MESSAGE_END",
        "RUN_FINISHED",
    ]
    evs = events(response)
    assert evs[1]["role"] == "assistant"
    assert evs[2]["delta"] == "hi"
    assert evs[1]["messageId"] == evs[2]["messageId"] == evs[3]["messageId"]


def test_the_run_events_carry_the_thread_and_run_ids_the_caller_sent():
    evs = events(post(Scripted([TextEvent("hi")]), run_input(thread="sess-9", run="run-9")))
    for e in (evs[0], evs[-1]):
        assert e["threadId"] == "sess-9"
        assert e["runId"] == "run-9"


def test_pieces_with_the_same_id_become_one_message():
    agent = Scripted([TextDelta("a", "Hel"), TextDelta("a", "lo"), TextEvent("next")])
    response = post(agent, run_input())
    assert types(response) == [
        "RUN_STARTED",
        "TEXT_MESSAGE_START",
        "TEXT_MESSAGE_CONTENT",
        "TEXT_MESSAGE_CONTENT",
        "TEXT_MESSAGE_END",
        "TEXT_MESSAGE_START",
        "TEXT_MESSAGE_CONTENT",
        "TEXT_MESSAGE_END",
        "RUN_FINISHED",
    ]
    evs = events(response)
    assert [e["delta"] for e in evs if e["type"] == "TEXT_MESSAGE_CONTENT"] == ["Hel", "lo", "next"]
    start_ids = [e["messageId"] for e in evs if e["type"] == "TEXT_MESSAGE_START"]
    assert len(set(start_ids)) == 2


def test_the_thread_id_is_the_session_and_the_last_user_message_is_the_text():
    agent = Scripted()
    messages = [
        {"id": "m1", "role": "user", "content": "first"},
        {"id": "m2", "role": "assistant", "content": "reply"},
        {"id": "m3", "role": "user", "content": "second"},
    ]
    post(agent, run_input(thread="sess-3", messages=messages))
    assert agent.calls == [("sess-3", "second")]


def test_a_failed_turn_ends_with_a_generic_run_error_and_no_finish():
    response = post(Scripted([TextEvent("partial")], fail=True), run_input())
    assert types(response)[-1] == "RUN_ERROR"
    assert "RUN_FINISHED" not in types(response)
    assert "secret detail" not in response.text
    # the message that was open is closed before the error
    assert types(response).count("TEXT_MESSAGE_START") == types(response).count("TEXT_MESSAGE_END")


def test_a_body_with_no_user_message_is_rejected():
    assert post(Scripted(), run_input(messages=[])).status_code == 422
    only_assistant = [{"id": "m1", "role": "assistant", "content": "x"}]
    assert post(Scripted(), run_input(messages=only_assistant)).status_code == 422


def test_a_body_that_is_not_an_ag_ui_run_input_is_rejected():
    assert post(Scripted(), {"session_id": "s1", "message": "hi"}).status_code == 422


def test_empty_text_makes_no_message():
    assert types(post(Scripted([TextEvent("")]), run_input())) == ["RUN_STARTED", "RUN_FINISHED"]


def create(surface, **extra):
    return {"version": "1.0", "createSurface": {"surfaceId": surface, "catalogId": "basic", **extra}}


def components(surface, *ids):
    return {"version": "1.0", "updateComponents": {"surfaceId": surface, "components": [{"id": i} for i in ids]}}


def snapshots(response):
    return [e for e in events(response) if e["type"] == "ACTIVITY_SNAPSHOT"]


def test_a_screen_becomes_an_activity_snapshot_of_type_a2ui_surface():
    op = create("s1")
    response = post(Scripted([A2uiEvent(op)]), run_input())
    (snap,) = snapshots(response)
    assert snap["activityType"] == "a2ui-surface"
    assert snap["replace"] is True
    assert snap["content"] == {"a2ui_operations": [op]}
    assert snap["content"]["a2ui_operations"][0]["version"] == "1.0"
    assert types(response) == ["RUN_STARTED", "ACTIVITY_SNAPSHOT", "RUN_FINISHED"]


def test_the_operations_of_one_screen_build_up_in_one_snapshot_that_replaces_the_last():
    ops = [create("s1"), components("s1", "root", "title")]
    snaps = snapshots(post(Scripted([A2uiEvent(o) for o in ops]), run_input()))
    assert [s["content"]["a2ui_operations"] for s in snaps] == [ops[:1], ops]
    assert snaps[0]["messageId"] == snaps[1]["messageId"]


def test_two_screens_in_one_turn_are_two_activities_that_do_not_mix():
    agent = Scripted([A2uiEvent(create("a")), A2uiEvent(create("b")), A2uiEvent(components("a", "root"))])
    snaps = snapshots(post(agent, run_input()))
    assert len({s["messageId"] for s in snaps}) == 2
    by_id = {}
    for s in snaps:
        by_id[s["messageId"]] = s["content"]["a2ui_operations"]  # the last snapshot of each screen
    shapes = sorted([[next(k for k in op if k != "version") for op in ops] for ops in by_id.values()])
    assert shapes == [["createSurface"], ["createSurface", "updateComponents"]]


def test_the_same_surface_id_in_two_runs_is_two_different_activities():
    one = snapshots(post(Scripted([A2uiEvent(create("customer-details"))]), run_input(run="r1")))
    two = snapshots(post(Scripted([A2uiEvent(create("customer-details"))]), run_input(run="r2")))
    assert one[0]["messageId"] != two[0]["messageId"]


def test_a_message_with_no_surface_id_is_dropped_without_breaking_the_run():
    agent = Scripted([A2uiEvent({"version": "1.0", "oops": {}}), TextEvent("hi")])
    response = post(agent, run_input())
    assert snapshots(response) == []
    assert types(response)[-1] == "RUN_FINISHED"


def test_a_status_line_is_a_step_and_the_next_one_closes_it():
    agent = Scripted([StatusEvent("Looking up the customer"), StatusEvent("Drawing a chart"), TextEvent("done")])
    response = post(agent, run_input())
    steps = [(e["type"], e["stepName"]) for e in events(response) if e["type"].startswith("STEP_")]
    assert steps == [
        ("STEP_STARTED", "Looking up the customer"),
        ("STEP_FINISHED", "Looking up the customer"),
        ("STEP_STARTED", "Drawing a chart"),
        ("STEP_FINISHED", "Drawing a chart"),
    ]
    # the last step is finished before the run is
    assert types(response)[-2:] == ["STEP_FINISHED", "RUN_FINISHED"]


def test_an_open_step_is_closed_before_a_run_error():
    response = post(Scripted([StatusEvent("Working")], fail=True), run_input())
    assert types(response) == ["RUN_STARTED", "STEP_STARTED", "STEP_FINISHED", "RUN_ERROR"]


def test_an_empty_status_line_makes_no_step():
    assert types(post(Scripted([StatusEvent("")]), run_input())) == ["RUN_STARTED", "RUN_FINISHED"]


CAPS = {"1.0": {"supportedCatalogIds": ["https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"]}}


def caps_entry(value):
    return {"description": "A2UI renderer capabilities", "value": value if isinstance(value, str) else json.dumps(value)}


def test_the_page_says_what_it_can_draw_in_a_context_entry():
    agent = Scripted()
    post(agent, run_input(context=[caps_entry(CAPS)]))
    assert agent.capabilities == [CAPS]


def test_without_that_entry_the_agent_is_told_nothing_was_sent():
    agent = Scripted()
    post(agent, run_input())
    post(agent, run_input(context=[{"description": "something else", "value": "x"}]))
    assert agent.capabilities == [None, None]


def test_other_context_entries_are_ignored_next_to_it():
    agent = Scripted()
    post(agent, run_input(context=[{"description": "the time", "value": "noon"}, caps_entry(CAPS)]))
    assert agent.capabilities == [CAPS]


def test_an_entry_that_is_not_json_or_not_capabilities_is_rejected():
    assert post(Scripted(), run_input(context=[caps_entry("not json")])).status_code == 422
    assert post(Scripted(), run_input(context=[caps_entry('["a"]')])).status_code == 422
    assert post(Scripted(), run_input(context=[caps_entry({"1.0": {"supportedCatalogIds": "nope"}})])).status_code == 422


# --- step 3b: a question for the user is an interrupt, the answer is a resume ---------------

FORM = {"version": "1.0", "createSurface": {"surfaceId": "ask-1", "catalogId": "c", "components": []}}
SCHEMA = {"type": "object", "properties": {"customer_name": {"type": "string"}}, "required": ["customer_name"]}


def asking():
    return Scripted([A2uiEvent(FORM), InterruptEvent(id="int-1", response_schema=SCHEMA)])


def test_a_paused_run_shows_the_form_and_finishes_with_an_interrupt():
    response = post(asking(), run_input("customer details"))
    assert types(response) == ["RUN_STARTED", "ACTIVITY_SNAPSHOT", "RUN_FINISHED"]
    finished = events(response)[-1]
    assert finished["outcome"] == {
        "type": "interrupt",
        "interrupts": [{"id": "int-1", "reason": "input_required", "responseSchema": SCHEMA}],
    }


def test_the_interrupt_carries_the_surface_id_of_its_form_in_its_metadata():
    agent = Scripted([A2uiEvent(FORM), InterruptEvent(id="int-1", surface_id="ask-1")])
    (interrupt,) = events(post(agent, run_input("hi")))[-1]["outcome"]["interrupts"]
    assert interrupt["metadata"] == {"surfaceId": "ask-1"}
    plain = events(post(Scripted([InterruptEvent(id="i")]), run_input("hi")))[-1]["outcome"]["interrupts"][0]
    assert "metadata" not in plain  # nothing to say, nothing sent


def test_open_steps_and_messages_are_closed_before_the_interrupt():
    agent = Scripted([TextDelta("a", "One moment."), StatusEvent("Asking"), A2uiEvent(FORM), InterruptEvent(id="i")])
    got = types(post(agent, run_input("hi")))
    assert got.index("TEXT_MESSAGE_END") < got.index("RUN_FINISHED")
    assert got.index("STEP_FINISHED") < got.index("RUN_FINISHED")
    assert events(post(agent, run_input("hi")))[-1]["outcome"]["type"] == "interrupt"


def test_a_run_that_did_not_pause_has_no_interrupt_outcome():
    finished = events(post(Scripted([TextEvent("hi")]), run_input()))[-1]
    assert finished["type"] == "RUN_FINISHED" and "outcome" not in finished


def resume_input(payload=None, status="resolved", interrupt="int-1", messages=None, **more):
    body = run_input(messages=messages if messages is not None else [], **more)
    entry = {"interruptId": interrupt, "status": status}
    if payload is not None:
        entry["payload"] = payload
    body["resume"] = [entry]
    return body


def test_a_resume_reaches_the_agent_as_answers_by_interrupt_id():
    agent = Scripted([TextEvent("Thanks.")], pending={"int-1"})
    response = post(agent, resume_input({"customer_name": "sajan"}, thread="t9", interrupt="int-1"))
    assert response.status_code == 200 and "RUN_FINISHED" in types(response)
    assert agent.answers == [{"int-1": {"customer_name": "sajan"}}]
    assert agent.calls[0][0] == "t9"


def test_a_resume_wins_over_the_old_user_message_in_the_history():
    agent = Scripted([TextEvent("ok")], pending={"int-1"})
    history = [{"id": "m1", "role": "user", "content": "customer details"}]
    post(agent, resume_input({"customer_name": "sajan"}, messages=history))
    assert agent.answers == [{"int-1": {"customer_name": "sajan"}}]
    assert agent.calls[0][1] != "customer details"  # the question that started the paused run is not sent again


def two_entries(second_payload=None, second_id="int-2"):
    body = resume_input({"customer_name": "a"})
    body["resume"].append({"interruptId": second_id, "status": "resolved", "payload": second_payload or {"customer_name": "b"}})
    return body


def test_several_resume_entries_are_all_passed_on():
    agent = Scripted([TextEvent("ok")], pending={"int-1", "int-2"})
    assert post(agent, two_entries()).status_code == 200
    assert agent.answers == [{"int-1": {"customer_name": "a"}, "int-2": {"customer_name": "b"}}]


def test_the_same_entry_sent_twice_is_one_answer_and_two_different_answers_for_one_id_are_refused():
    agent = Scripted([TextEvent("ok")], pending={"int-1"})
    assert post(agent, two_entries({"customer_name": "a"}, second_id="int-1")).status_code == 200  # replay is safe
    assert agent.answers == [{"int-1": {"customer_name": "a"}}]
    assert post(Scripted(), two_entries({"customer_name": "other"}, second_id="int-1")).status_code == 422


def test_a_resume_that_cannot_be_used_is_a_422():
    history = [{"id": "m1", "role": "user", "content": "customer details"}]
    agent = Scripted()
    for body in (
        resume_input(messages=history),  # resolved with no payload
        resume_input(["not", "an", "object"], messages=history),
    ):
        assert post(agent, body).status_code == 422
    assert agent.calls == []  # nothing ran, and the history's user message did not hide the problem


def test_an_id_the_agent_does_not_know_ends_the_run_with_its_own_message_not_the_generic_one():
    agent = Scripted(pending={"int-1"})
    response = post(agent, resume_input({"customer_name": "x"}, interrupt="wrong"))
    assert response.status_code == 200
    assert types(response) == ["RUN_STARTED", "RUN_ERROR"]
    error = events(response)[-1]
    assert error["message"] == "The resume must answer every open question, and only those."
    assert error["code"] == "invalid_resume"


def test_the_old_rule_for_a_run_with_no_user_message_still_holds():
    assert post(Scripted(), run_input(messages=[])).status_code == 422


def test_a_cancelled_entry_reaches_the_agent_as_a_cancel_whatever_it_carries():
    agent = Scripted([TextEvent("ok")], pending={"int-1", "int-2", "int-3"})
    body = resume_input(status="cancelled")
    body["resume"].append({"interruptId": "int-2", "status": "cancelled", "payload": {"ignored": True}})
    body["resume"].append({"interruptId": "int-3", "status": "resolved", "payload": {"customer_name": "a"}})
    assert post(agent, body).status_code == 200
    assert agent.answers == [{"int-1": cancelled(), "int-2": cancelled(), "int-3": {"customer_name": "a"}}]


def test_the_same_id_cancelled_and_resolved_is_refused():
    body = resume_input({"customer_name": "a"})
    body["resume"].append({"interruptId": "int-1", "status": "cancelled"})
    assert post(Scripted(), body).status_code == 422


def test_the_old_turn_route_is_gone():
    assert TestClient(create_app(Scripted())).post("/turn", json={"session_id": "s", "message": "hi"}).status_code == 404
