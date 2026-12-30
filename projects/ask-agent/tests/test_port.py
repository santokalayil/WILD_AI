import asyncio
import json

import pytest

from ask_agent.port import Agent, ResumeError, TextEvent, parse_action

ACTION = {
    "version": "1.0",
    "action": {
        "name": "provide_customer_name",
        "surfaceId": "s",
        "sourceComponentId": "b",
        "timestamp": "2026-12-25T03:01:45.074Z",
        "context": {"customer_name": "santo"},
    },
}


def test_parse_action_returns_the_action_payload():
    assert parse_action(json.dumps(ACTION))["name"] == "provide_customer_name"


def test_parse_action_ignores_plain_text_and_other_json():
    assert parse_action("just text") is None
    assert parse_action('{"no": "action"}') is None


# --- the resume rules live in the port, so an adapter inherits them -------------------------------------------

class Minimal(Agent):
    """The least an adapter has to write: its own turn, and (if it asks questions) which are open."""

    def __init__(self, pending=()):
        self.pending = set(pending)
        self.ran_with = []

    async def open_questions(self, session_id):
        return set(self.pending)

    async def take_turn(self, session_id, message, renderer_capabilities=None, answers=None):
        self.ran_with.append(answers)
        yield TextEvent("ok")


def collect(agent, **kwargs):
    async def go():
        return [event async for event in agent.run_turn("s1", "hi", **kwargs)]

    return asyncio.run(go())


def test_a_turn_without_answers_just_runs():
    agent = Minimal(pending={"q1"})
    assert [e.text for e in collect(agent)] == ["ok"]
    assert agent.ran_with == [None]


def test_answers_that_cover_exactly_the_open_questions_run():
    agent = Minimal(pending={"q1", "q2"})
    collect(agent, answers={"q1": {"a": 1}, "q2": {"a": 2}})
    assert agent.ran_with == [{"q1": {"a": 1}, "q2": {"a": 2}}]


def test_answers_with_nothing_open_are_refused_and_nothing_runs():
    agent = Minimal()
    with pytest.raises(ResumeError, match="Nothing is waiting"):
        collect(agent, answers={"q1": {"a": 1}})
    assert agent.ran_with == []


def test_a_missing_answer_is_refused_and_nothing_runs():
    agent = Minimal(pending={"q1", "q2"})
    with pytest.raises(ResumeError, match="every open question"):
        collect(agent, answers={"q1": {"a": 1}})
    assert agent.ran_with == []


def test_an_unknown_id_is_refused_and_nothing_runs():
    agent = Minimal(pending={"q1"})
    with pytest.raises(ResumeError, match="only those"):
        collect(agent, answers={"q1": {"a": 1}, "zzz": {"a": 2}})
    assert agent.ran_with == []


def test_an_adapter_that_never_asks_questions_needs_no_open_questions_method():
    class Plain(Agent):
        async def take_turn(self, session_id, message, renderer_capabilities=None, answers=None):
            yield TextEvent("ok")

    with pytest.raises(ResumeError, match="Nothing is waiting"):
        collect(Plain(), answers={"q1": {"a": 1}})


def test_an_adapter_must_write_its_own_turn():
    class Empty(Agent):
        pass

    with pytest.raises(TypeError):
        Empty()
