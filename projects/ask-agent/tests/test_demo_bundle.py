import asyncio

from langchain_core.messages import AIMessage

from ask_agent.context import SanContext
from ask_agent.features import FEATURES
from ask_agent.san_agent import build_agent
from support import Spy, demo_bundle


def test_the_demo_enables_every_shared_feature():
    assert set(demo_bundle().profile.features) == set(FEATURES)  # the showcase cannot fall behind


def test_the_demo_has_a_local_subagent():
    subs = demo_bundle().subagents
    assert [s["name"] for s in subs] == ["sales-analyst"]
    assert {t.name for t in subs[0]["tools"]} == {"get_sales", "get_sales_summary"}


def test_the_demo_has_the_customer_and_sales_tools():
    names = {tool.name for tool in demo_bundle().tools}
    assert {"get_customer_details", "get_sales", "get_sales_summary", "list_customers", "agent_name", "user_name"} <= names


def test_the_demo_prompt_text_has_the_customer_rules():
    text = demo_bundle().prompt_parts.client_text
    assert "list_customers" in text and "customer" in text


def test_build_agent_defaults_to_the_demo():
    model = Spy(messages=iter([AIMessage(content="hi")]), offered=[], prompts=[])
    config = {"configurable": {"thread_id": "t"}, "recursion_limit": 10}
    asyncio.run(build_agent(model).ainvoke({"messages": [{"role": "user", "content": "hello"}]}, config=config, context=SanContext(user_name="x")))
    assert {"ask_user", "show_chart", "get_sales", "list_customers", "task"} <= set(model.offered[0])
