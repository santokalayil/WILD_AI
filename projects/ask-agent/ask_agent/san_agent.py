"""The Deep Agent, assembled in the same order as the notebook."""

import uuid
from collections.abc import AsyncIterator

from a2ui.core import A2uiError
from deepagents import create_deep_agent
from deepagents.graph import DeepAgentState
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AnyMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import ValidationError

from ask_agent import atoui
from ask_agent.ask_chart import show_chart
from ask_agent.ask_widgets import show_stats, show_table
from ask_agent.ask_form import ANSWER_EVENT
from ask_agent.ask_user import ask_user
from ask_agent.capabilities import catalog_names, supported_catalog_ids
from ask_agent.context import SanContext
from ask_agent.forms import FormRejected, form_problems, retry_message
from ask_agent.llm import DEPLOYMENT, SanChatLiteLLM
from ask_agent.logger import get_logger
from ask_agent.port import A2uiEvent, Agent, Event, TextEvent, parse_action
from ask_agent.reply import split_reply
from ask_agent.tools import agent_name, get_customer_details, get_sales, get_sales_summary, list_customers, user_name
from ask_agent.turnlog import describe_a2ui, describe_catalogs, describe_event_text, describe_request

log = get_logger(__name__)

FILL_IN = "Please fill in every field of the form above, then click again."
MAX_ATTEMPTS = 2  # the first try, and one retry after telling the model what was wrong


def charts_of_this_turn(messages: list[AnyMessage]) -> list[dict]:
    """The A2UI messages that tools handed over (as artifacts) since the user's last message."""
    start = max((i for i, m in enumerate(messages) if m.type == "human"), default=-1) + 1
    found = []
    for message in messages[start:]:
        artifact = getattr(message, "artifact", None) if message.type == "tool" else None
        if isinstance(artifact, dict) and "a2ui" in artifact:
            found.append(artifact["a2ui"])
    return found


class SanDeepAgentState(DeepAgentState): ...


SYSTEM_PROMPT = (
    """You are SanAI, a helpful assistant.

When a tool needs a value you don't have, first try to get it with another tool.
If no tool can supply it, ask the user.
Never use placeholders or guess missing parameters in tool calls.
If you are unsure what the user means, ask before acting.

To ask the user for a value, call the ask_user tool once, with every field you need. Do not write forms yourself.
If you know every valid value for a field (for example the customer names from list_customers), pass them as that field's options, so the user picks from a dropdown. If you do not know them, leave options out and the user types the value.
Its result is the user's answer as JSON. A user message that is JSON with an 'action' key is also an answer to a form.
To show numbers as a picture, get them from a tool first, then call show_chart. Never invent numbers.
To show rows of data, call show_table. To show a few headline numbers, call show_stats. Get the data from a tool first.
For any other UI you write, every surface is new: always use surface("new-unique-id") and never use update=true.

"""
    + atoui.gen.create_processor(atoui.caps).prompt_snippet
)
system_message = SystemMessage(content=SYSTEM_PROMPT)


def build_agent(model: BaseChatModel, checkpointer=None):
    """The notebook's `create_deep_agent(...)` call. Tests pass a scripted model."""
    return create_deep_agent(
        model=model,
        system_prompt=system_message,
        state_schema=SanDeepAgentState,
        checkpointer=checkpointer or InMemorySaver(),
        middleware=[],
        tools=[
            agent_name,
            user_name,
            get_customer_details,
            get_sales,
            get_sales_summary,
            list_customers,
            ask_user,
            show_chart,
            show_table,
            show_stats,
        ],
        context_schema=SanContext,
    )


def build_default_agent():
    """The real agent: the Azure model through LiteLLM, as in the notebook."""
    return build_agent(SanChatLiteLLM(model=f"azure/{DEPLOYMENT}"))


class SanAgent(Agent):
    """Plugs the Deep Agent graph into the `Agent` port, one `run_turn` per user turn."""

    def __init__(self, graph, user_name: str, user_id: str = "demo-user") -> None:
        self.graph = graph
        self.user_name = user_name
        self.user_id = user_id  # for traces only. It must be an id, never the name.

    def _config(self, session_id: str, catalogs: list[str] | None = None) -> dict:
        # Same fields as the notebook's tracing_config. The session id is the thread id, so
        # the checkpointer keeps one conversation per session.
        metadata = {  # for tracing only
            "user_id": self.user_id,
            "thread_id": session_id,  # groups turns into a thread in LangSmith
        }
        if catalogs is not None:  # what the client said it can draw this turn
            metadata["a2ui_catalogs"] = catalogs
        return {
            "run_name": "ask-agent turn",
            "metadata": metadata,
            "max_concurrency": 4,
            "recursion_limit": 10,
            "configurable": {"thread_id": session_id},
            "run_id": uuid.uuid7(),  # new for every run, or only the first one is recorded
        }

    async def _waiting(self, session_id: str) -> bool:
        """True while this session's run is paused on an ask_user form."""
        state = await self.graph.aget_state({"configurable": {"thread_id": session_id}})
        return bool(state.interrupts)

    async def run_turn(
        self, session_id: str, message: str, renderer_capabilities: dict | None = None
    ) -> AsyncIterator[Event]:
        ids = supported_catalog_ids(renderer_capabilities)
        catalogs = None if ids is None else catalog_names(ids)
        log.info("turn in  session=%s %s %s", session_id, describe_catalogs(catalogs), describe_request(message))
        graph_input: dict | Command = {"messages": [{"role": "user", "content": message}]}
        if await self._waiting(session_id):
            action = parse_action(message)
            if action is None or action.get("name") != ANSWER_EVENT:
                # Only the form's own button answers it. A new run now would break the paused one.
                yield self._said(session_id, "Please answer the form above first.")
                return
            if not action.get("context"):  # LangGraph ignores an empty resume and would draw the form again
                yield self._said(session_id, FILL_IN)
                return
            graph_input = Command(resume=action["context"])

        events: list[Event] = []
        problems: list[str] = []
        charts: list[dict] = []
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                result = await self.graph.ainvoke(
                    graph_input,
                    config=self._config(session_id, catalogs),
                    context=SanContext(user_name=self.user_name),
                )
            except ValidationError:  # the answer did not fit; nothing was saved, the form is still open
                yield self._said(session_id, FILL_IN)
                return
            if result.get("__interrupt__"):  # the run paused on ask_user: the form was built in code
                for pause in result["__interrupt__"]:
                    for form in pause.value["a2ui"]:
                        yield self._sent(session_id, A2uiEvent(form))
                return
            charts += charts_of_this_turn(result["messages"])
            try:
                events = split_reply(result["messages"][-1].text)
                problems = form_problems(events)
            except A2uiError as exc:  # the text is not valid A2UI
                events, problems = [], [str(exc)]
            if not problems:
                break
            log.warning("turn rejected session=%s attempt=%d problems=%s", session_id, attempt, problems)
            # sent in the same thread, so the model sees its mistake
            graph_input = {"messages": [{"role": "user", "content": retry_message(problems)}]}
        else:
            raise FormRejected("; ".join(problems))

        for event in events:
            yield self._sent(session_id, event)
        for chart in charts:  # drawn after the sentence that introduces them
            yield self._sent(session_id, A2uiEvent(chart))

    def _said(self, session_id: str, text: str) -> TextEvent:
        return self._sent(session_id, TextEvent(text))

    def _sent(self, session_id: str, event: Event) -> Event:
        if isinstance(event, TextEvent):
            log.info("turn out session=%s %s", session_id, describe_event_text(event.text))
        elif isinstance(event, A2uiEvent):
            log.info("turn out session=%s %s", session_id, describe_a2ui(event.message))
        return event
