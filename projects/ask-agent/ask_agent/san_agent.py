"""The Deep Agent, assembled in the same order as the notebook."""

import time
import uuid
from collections.abc import AsyncIterator

from deepagents import create_deep_agent
from deepagents.graph import DeepAgentState
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import ValidationError

from ask_agent.ask_chart import show_chart
from ask_agent.ask_widgets import show_stats, show_table
from ask_agent.ask_user import ask_user
from ask_agent.capabilities import catalog_names, supported_catalog_ids
from ask_agent.context import SanContext
from ask_agent.end_turn import EndAfterWidgets
from ask_agent.forms import FormRejected, form_problems, retry_message
from ask_agent.llm import DEPLOYMENT, SanChatLiteLLM
from ask_agent.logger import get_logger
from ask_agent.page_support import SYSTEM_PROMPT, PageSupport
from ask_agent.port import (
    ANSWER_EVENT,
    CANCEL_EVENT,
    A2uiEvent,
    Agent,
    Event,
    InterruptEvent,
    ResumeError,
    StatusEvent,
    TextEvent,
    cancelled,
    parse_action,
    surface_id,
)
from ask_agent.progress import ToolLabel, labels_of
from ask_agent.stream import TurnStream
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


class SanDeepAgentState(DeepAgentState): ...


system_message = SystemMessage(content=SYSTEM_PROMPT)

# One list, so the graph and the status labels (`labels_of(TOOLS)`) can never disagree about which tools exist.
TOOLS = [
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
]


def build_agent(model: BaseChatModel, checkpointer=None):
    """The notebook's `create_deep_agent(...)` call. Tests pass a scripted model."""
    return create_deep_agent(
        model=model,
        system_prompt=system_message,
        state_schema=SanDeepAgentState,
        checkpointer=checkpointer or InMemorySaver(),
        middleware=[PageSupport(), EndAfterWidgets()],
        tools=TOOLS,
        context_schema=SanContext,
    )


def build_default_agent():
    """The real agent: the Azure model through LiteLLM, as in the notebook."""
    return build_agent(SanChatLiteLLM(model=f"azure/{DEPLOYMENT}"))


class SanAgent(Agent):
    """Plugs the Deep Agent graph into the `Agent` port, one `run_turn` per user turn."""

    def __init__(
        self,
        graph,
        user_name: str,
        user_id: str = "demo-user",
        widgets: WidgetConfig | None = None,
        labels: dict[str, ToolLabel] | None = None,
    ) -> None:
        self.graph = graph
        self.labels = labels if labels is not None else labels_of(TOOLS)  # each tool's own status label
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

    def _stream_modes(self) -> list[str]:
        # The switch does two things on purpose. Not asking for "custom" at all makes LangGraph's stream writer a
        # no-op, so a tool that reports progress costs nothing when it is off; the reader also drops such parts
        # (`progress=`) as a second guard. The lines that name the tool and "Thinking…" never depend on this.
        modes = ["messages", "updates", "tasks"]
        return modes + ["custom"] if self.widgets.tool_progress else modes  # "custom" is what tools report about themselves

    async def _pending(self, session_id: str) -> set[str]:
        """The ids of the ask_user questions this session's run is paused on."""
        state = await self.graph.aget_state({"configurable": {"thread_id": session_id}})
        return {pause.id for pause in state.interrupts}

    async def _waiting(self, session_id: str) -> bool:
        """True while this session's run is paused on an ask_user form."""
        return bool(await self._pending(session_id))

    async def run_turn(
        self,
        session_id: str,
        message: str,
        renderer_capabilities: dict | None = None,
        answers: dict[str, dict] | None = None,
    ) -> AsyncIterator[Event]:
        ids = supported_catalog_ids(renderer_capabilities)
        catalogs = None if ids is None else catalog_names(ids)
        what = f"answers to {len(answers)} question(s)" if answers is not None else describe_request(message)
        log.info("turn in  session=%s %s %s", session_id, describe_catalogs(catalogs), what)
        graph_input: dict | Command = {"messages": [{"role": "user", "content": message}]}
        if answers is not None:
            # Answers by interrupt id. The list must be exactly the open questions: a missing one is not
            # "abandoned" (the AG-UI spec is explicit), and an unknown one means the client is answering
            # something else. Either way nothing runs, so the open questions stay open.
            pending = await self._pending(session_id)
            if not pending:
                raise ResumeError("Nothing is waiting for an answer.")
            if set(answers) != pending:
                raise ResumeError("The resume must answer every open question, and only those.")
            graph_input = Command(resume=answers)  # LangGraph takes a map of interrupt id to answer
        elif pending := await self._pending(session_id):
            action = parse_action(message)
            if action is not None and action.get("name") == CANCEL_EVENT:
                # The Skip button. The click names no question, so it skips every open one (usually there is one).
                graph_input = Command(resume={pause_id: cancelled() for pause_id in pending})
            elif action is None or action.get("name") != ANSWER_EVENT:
                # Only the form's own buttons answer it. A new run now would break the paused one.
                yield self._said(session_id, "Please answer the form above first.")
                return
            elif not action.get("context"):  # LangGraph ignores an empty resume and would draw the form again
                yield self._said(session_id, FILL_IN)
                return
            else:
                graph_input = Command(resume=action["context"])

        started = time.monotonic()
        first = True
        problems: list[str] = []
        for attempt in range(1, MAX_ATTEMPTS + 1):
            reader = TurnStream(show_text=attempt == 1, labels=self.labels, progress=self.widgets.tool_progress)  # a retry must not say the words again
            try:
                async for part in self.graph.astream(
                    graph_input,
                    config=self._config(session_id, catalogs),
                    context=SanContext(user_name=self.user_name, catalogs=catalogs, widgets=self.widgets),
                    stream_mode=self._stream_modes(),
                    version="v2",
                    subgraphs=True,
                ):
                    for event in reader.feed(part):
                        if first and not isinstance(event, StatusEvent):  # a status line is not the answer yet
                            first = False
                            log.info("turn first answer session=%s after %.0f ms", session_id, 1000 * (time.monotonic() - started))
                        yield self._sent(session_id, event)
                for event in reader.finish():
                    yield self._sent(session_id, event)
            except ValidationError:  # the answer did not fit; nothing was saved, the form is still open
                yield self._said(session_id, FILL_IN)
                return
            for text in reader.said.values():
                if text.strip():
                    self._sent(session_id, TextEvent(text.strip()))  # only to log what was said
            state = await self.graph.aget_state({"configurable": {"thread_id": session_id}})
            log.info("turn usage session=%s %s", session_id, describe_usage(state.values["messages"]))
            if state.interrupts:  # the run paused on ask_user: the form was built in code
                for pause in state.interrupts:
                    forms = pause.value["a2ui"]
                    for form in forms:
                        yield self._sent(session_id, A2uiEvent(form))
                    # AG-UI wants the pause itself too, with the shape of the answer. The tool put the plain
                    # answer's schema in the value on purpose: LangGraph's own response schema also allows a
                    # decline, and a decline is a status in AG-UI, not part of the answer.
                    surface = surface_id(forms[0]) if forms else None
                    yield InterruptEvent(id=pause.id, response_schema=pause.value.get("answer_schema"), surface_id=surface)
                return
            forms = [A2uiEvent(m) for m in reader.held()]
            problems = [reader.problem()] if reader.problem() else form_problems(forms)
            if not problems:
                for form in forms:
                    yield self._sent(session_id, form)
                return
            log.warning("turn rejected session=%s attempt=%d problems=%s", session_id, attempt, problems)
            # sent in the same thread, so the model sees its mistake
            graph_input = {"messages": [{"role": "user", "content": retry_message(problems)}]}
        raise FormRejected("; ".join(problems))

    def _said(self, session_id: str, text: str) -> TextEvent:
        return self._sent(session_id, TextEvent(text))

    def _sent(self, session_id: str, event: Event) -> Event:
        if isinstance(event, TextEvent):
            log.info("turn out session=%s %s", session_id, describe_event_text(event.text))
        elif isinstance(event, A2uiEvent):
            log.info("turn out session=%s %s", session_id, describe_a2ui(event.message))
        return event
