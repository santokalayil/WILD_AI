"""Shared helpers: a scripted model that remembers what it was offered, and a way to run a turn."""

import asyncio
import functools
import json
import re

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGenerationChunk

from ask_agent.bundle.loader import Bundle, load_bundle
from ask_agent.context import SanContext
from ask_agent.page_support import system_prompt as shared_system_prompt
from ask_agent.port import A2uiEvent, TextDelta, TextEvent

WIDGETS = {"show_chart", "show_table", "show_stats"}


class FakeChat(GenericFakeChatModel):
    """The library's fake model drops tool calls when it streams. This one sends the words one by one,
    then the tool calls, like a real model."""

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        message = self._generate(messages, stop=stop, run_manager=run_manager, **kwargs).generations[0].message
        for token in filter(None, re.split(r"(\s)", message.text)):
            chunk = ChatGenerationChunk(message=AIMessageChunk(content=token, id=message.id))
            if run_manager:
                run_manager.on_llm_new_token(token, chunk=chunk)
            yield chunk
        if message.usage_metadata or message.response_metadata:  # what the real model reports at the end
            yield ChatGenerationChunk(
                message=AIMessageChunk(
                    content="", id=message.id, usage_metadata=message.usage_metadata, response_metadata=message.response_metadata
                )
            )
        if message.tool_calls:
            calls = [
                {"name": c["name"], "args": json.dumps(c["args"]), "id": c["id"], "index": i}
                for i, c in enumerate(message.tool_calls)
            ]
            yield ChatGenerationChunk(message=AIMessageChunk(content="", id=message.id, tool_call_chunks=calls))


def collapse(events):
    """The turn as the page ends up showing it: each streamed message as one text, status lines dropped."""
    out, open_id = [], None
    for event in events:
        if isinstance(event, TextDelta):
            if event.id == open_id:
                out[-1] = TextEvent(out[-1].text + event.text)
            else:
                out.append(TextEvent(event.text))
                open_id = event.id
        elif isinstance(event, (TextEvent, A2uiEvent)):
            out.append(event)
            open_id = None
    return [TextEvent(e.text.strip()) if isinstance(e, TextEvent) else e for e in out if not (isinstance(e, TextEvent) and not e.text.strip())]


class Spy(FakeChat):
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


@functools.cache
def demo_bundle() -> Bundle:
    """The shipped demo bundle, loaded once. It is what `build_agent(model)` uses when no bundle is given."""
    return load_bundle()


def demo_tool(name: str):
    """One of the demo bundle's tools by name (the customer and sales tools live in the bundle now)."""
    return next(tool for tool in demo_bundle().tools if tool.name == name)


def system_prompt(level: str, config=None) -> str:
    """The system prompt for the demo bundle, as the agent builds it. Most prompt tests are about the demo."""
    return shared_system_prompt(level, config, demo_bundle().prompt_parts)


SYSTEM_PROMPT = system_prompt("all")
