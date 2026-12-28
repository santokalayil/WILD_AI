"""Shared helpers: a scripted model that remembers what it was offered, and a way to run a turn."""

import asyncio
import json

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from ask_agent.context import SanContext

WIDGETS = {"show_chart", "show_table", "show_stats"}


class Spy(GenericFakeChatModel):
    """Plays back fixed replies; remembers the tools it was offered and the prompt it saw."""

    offered: list = []
    prompts: list = []

    def bind_tools(self, tools, **kwargs):
        self.offered.append(sorted(getattr(t, "name", None) or t["name"] for t in tools))
        return self

    def _generate(self, messages, *args, **kwargs):
        self.prompts.append(messages[0].text)
        return super()._generate(messages, *args, **kwargs)


def spy(*replies):
    return Spy(messages=iter(replies), offered=[], prompts=[])


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def ask(agent, catalogs, thread="t", widgets=None):
    config = {"configurable": {"thread_id": thread}, "recursion_limit": 10}
    context = SanContext(user_name="Test User", catalogs=catalogs, widgets=widgets)
    messages = {"messages": [{"role": "user", "content": "hello"}]}
    return asyncio.run(agent.ainvoke(messages, config=config, context=context))


def paused_form(agent, thread="t"):
    state = asyncio.run(agent.aget_state({"configurable": {"thread_id": thread}}))
    return json.dumps(state.interrupts[0].value)


class PrefixSpy(Spy):
    """Also remembers the full tool schemas, in the order they were offered, for each model call."""

    schemas: list = []

    def bind_tools(self, tools, **kwargs):
        from langchain_core.utils.function_calling import convert_to_openai_tool

        self.schemas.append(json.dumps([convert_to_openai_tool(t) for t in tools], sort_keys=False))
        return super().bind_tools(tools, **kwargs)
