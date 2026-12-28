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

from ask_agent.ask_chart import show_chart
from ask_agent.ask_widgets import show_stats, show_table
from ask_agent.ask_form import ANSWER_EVENT
from ask_agent.ask_user import ask_user
from ask_agent.capabilities import catalog_names, supported_catalog_ids
from ask_agent.context import SanContext
from ask_agent.end_turn import EndAfterWidgets
from ask_agent.forms import FormRejected, form_problems, retry_message
from ask_agent.llm import DEPLOYMENT, SanChatLiteLLM
from ask_agent.logger import get_logger
from ask_agent.page_support import SYSTEM_PROMPT, PageSupport
from ask_agent.port import A2uiEvent, Agent, Event, TextEvent, parse_action
from ask_agent.reply import split_reply
from ask_agent.tools import agent_name, get_customer_details, get_sales, get_sales_summary, list_customers, user_name
from ask_agent.widgets import WidgetConfig, load_widget_config
from ask_agent.turnlog import describe_a2ui, describe_catalogs, describe_event_text, describe_request, describe_usage

log = get_logger(__name__)

FILL_IN = "Please fill in every field of the form above, then click again."
# The notebook's cap was 10, which allowed three tool rounds and the answer. A round now costs three graph steps (the
# early-end middleware's, the model's and the tools'), and a turn needs four more at its start and end, so 20 allows
# five rounds and the answer. It is a safety cap against a runaway loop, not a budget.
RECURSION_LIMIT = 20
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


def reply_text(messages: list[AnyMessage]) -> str:
    """What the model said this turn. When the turn ended right after the widgets were drawn, the last message
    is a tool result, so the sentence is the one the model wrote together with the widget call."""
    last = messages[-1]
    if last.type != "tool":
        return last.text
    return next((m.text for m in reversed(messages) if m.type == "ai"), "")


class SanDeepAgentState(DeepAgentState): ...


system_message = SystemMessage(content=SYSTEM_PROMPT)


def build_agent(model: BaseChatModel, checkpointer=None):
    """The notebook's `create_deep_agent(...)` call. Tests pass a scripted model."""
    return create_deep_agent(
        model=model,
        system_prompt=system_message,
        state_schema=SanDeepAgentState,
        checkpointer=checkpointer or InMemorySaver(),
        middleware=[PageSupport(), EndAfterWidgets()],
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

    def __init__(self, graph, user_name: str, user_id: str = "demo-user", widgets: WidgetConfig | None = None) -> None:
        self.graph = graph
        self.widgets = widgets or load_widget_config()  # which widgets may be used; read once at start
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
            "recursion_limit": RECURSION_LIMIT,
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
                    context=SanContext(user_name=self.user_name, catalogs=catalogs, widgets=self.widgets),
                )
            except ValidationError:  # the answer did not fit; nothing was saved, the form is still open
                yield self._said(session_id, FILL_IN)
                return
            log.info("turn usage session=%s %s", session_id, describe_usage(result["messages"]))
            if result.get("__interrupt__"):  # the run paused on ask_user: the form was built in code
                for pause in result["__interrupt__"]:
                    for form in pause.value["a2ui"]:
                        yield self._sent(session_id, A2uiEvent(form))
                return
            charts += charts_of_this_turn(result["messages"])
            try:
                events = split_reply(reply_text(result["messages"]))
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
