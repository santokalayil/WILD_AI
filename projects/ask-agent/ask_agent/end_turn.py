"""End the turn as soon as the widgets are drawn, instead of paying for one more model call.

After a chart or table is drawn, the model's next call only writes a short closing line, yet it
re-reads the whole prompt (about 7,000 tokens). The sentence worth saying is written in the same
message as the widget call, so the turn can end there.
"""

from langchain.agents.middleware import AgentMiddleware, hook_config
from langchain_core.messages import AnyMessage

from ask_agent.widgets import load_widget_config

WIDGET_TOOLS = {"show_chart", "show_table", "show_stats"}


def drew_only_widgets(messages: list[AnyMessage]) -> bool:
    """True when the model's last step called only widget tools, and every one of them worked.

    A failed widget does not count: the model must see the error and try again. A data tool called in
    the same step does not count either: the model still has to look at its result.
    """
    last_ai = max((i for i, m in enumerate(messages) if m.type == "ai"), default=None)
    if last_ai is None:
        return False
    calls = messages[last_ai].tool_calls
    after = messages[last_ai + 1 :]
    results = [m for m in after if m.type == "tool"]
    if len(results) != len(after):  # something newer than the tool results, such as the user's next message
        return False
    if not calls or not all(c["name"] in WIDGET_TOOLS for c in calls):
        return False
    answered = {m.tool_call_id for m in results if m.status != "error"}
    return all(c["id"] in answered for c in calls)


class EndAfterWidgets(AgentMiddleware):
    """Jump to the end instead of calling the model again, when the config allows it."""

    def _done(self, state, runtime) -> dict | None:
        context = getattr(runtime, "context", None)
        config = getattr(context, "widgets", None) or load_widget_config()
        if config.end_turn_after_widgets and drew_only_widgets(state["messages"]):
            return {"jump_to": "end"}
        return None

    @hook_config(can_jump_to=["end"])
    def before_model(self, state, runtime):
        return self._done(state, runtime)

    @hook_config(can_jump_to=["end"])
    async def abefore_model(self, state, runtime):
        return self._done(state, runtime)
