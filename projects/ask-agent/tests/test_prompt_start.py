"""The start of every model request must be identical from call to call, so the provider's prompt cache keeps hitting.

The first part of a request (tools, then the system prompt) is cached by exact match. One changed character there
means the whole start is billed again at the full price (the cache write price on top), on every call.
"""

import datetime

from langchain_core.messages import AIMessage
from support import PrefixSpy, ask, call

from ask_agent.context import SanContext
from ask_agent.san_agent import build_agent


def start_of_requests(user_name: str, thread: str, catalogs=None, calls=2):
    """The system prompt and tool schemas of each model call in one turn that needs `calls` calls."""
    steps = [call("user_name")] * (calls - 1) + [AIMessage(content="done")]
    model = PrefixSpy(messages=iter(steps), offered=[], prompts=[], schemas=[])
    agent = build_agent(model)
    config = {"configurable": {"thread_id": thread}, "recursion_limit": 10}
    import asyncio

    asyncio.run(
        agent.ainvoke(
            {"messages": [{"role": "user", "content": "hello"}]},
            config=config,
            context=SanContext(user_name=user_name, catalogs=catalogs),
        )
    )
    return model.prompts, model.schemas


def test_the_start_is_the_same_on_every_call_of_a_turn():
    prompts, schemas = start_of_requests("Pat Example", "t1", calls=3)
    assert len(prompts) == 3
    assert len(set(prompts)) == 1 and len(set(schemas)) == 1


def test_the_start_is_the_same_for_every_user_and_session():
    one = start_of_requests("Pat Example", "session-one")
    other = start_of_requests("Someone Else", "session-two")
    assert one == other


def test_nothing_that_changes_is_in_the_start():
    prompts, schemas = start_of_requests("Pat Example", "session-secret-id")
    start = prompts[0] + schemas[0]
    assert "Pat Example" not in start and "session-secret-id" not in start
    assert str(datetime.date.today()) not in start and datetime.datetime.now().strftime("%H:%M") not in start


def test_the_start_changes_only_with_what_the_page_can_draw():
    all_tools = start_of_requests("Pat", "a", catalogs=["basic", "ask"])
    again = start_of_requests("Pat", "b", catalogs=["basic", "ask"])
    basic = start_of_requests("Pat", "c", catalogs=["basic"])
    assert all_tools == again
    assert all_tools != basic  # a different page gets its own (also stable) start
    assert len(set(basic[0])) == 1
