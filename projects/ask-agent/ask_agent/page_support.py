"""Offer the model only what the page can draw and the config allows, fresh on every turn."""

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import SystemMessage

from ask_agent import atoui
from ask_agent.widgets import CHOICE_WIDGETS, WidgetConfig, effective, load_widget_config, tier

# The prompt is cut into pieces. With everything allowed they join into the one text the agent always had.
GENERAL = """You are SanAI, a helpful assistant.

When a tool needs a value you don't have, first try to get it with another tool.
If no tool can supply it, ask the user.
Never use placeholders or guess missing parameters in tool calls.
If you are unsure what the user means, ask before acting.

"""
ASK_USER = (
    "To ask the user for a value, call the ask_user tool once, with every field you need. Do not write forms yourself.\n"
    "When a request needs one specific item (a customer, for example) and the user has not named it in this message, "
    "ask which one with ask_user. Do not pick one from earlier messages, and do not show every item instead of asking.\n"
)
OPTIONS = (
    "If you know every valid value for a field (for example the customer names from list_customers), "
    "pass them as that field's options, so the user picks one instead of typing. "
    "If a tool can list the valid values, call it first. "
    "If you do not know them, leave options out and the user types the value.\n"
)
ANSWER = (
    "Its result is the user's answer as JSON. "
    "A user message that is JSON with an 'action' key is also an answer to a form.\n"
)
CHART = "To show numbers as a picture, get them from a tool first, then call show_chart. Never invent numbers.\n"
TABLE = "To show rows of data, call show_table. "
STATS = "To show a few headline numbers, call show_stats. "
FROM_A_TOOL = "Get the data from a tool first.\n"
OTHER_UI = (
    'For any other UI you write, every surface is new: always use surface("new-unique-id") '
    "and never use update=true.\n\n"
)
SNIPPET = atoui.gen.create_processor(atoui.caps).prompt_snippet

# What to tell the model when the page cannot draw something, or the config does not allow it.
NOTE_NONE = (
    "\nThe page you are talking to cannot draw forms or any other UI. "
    "Reply in plain text only. When you need a value from the user, ask for it in words.\n"
)
NO_FORMS = "\nYou cannot ask with a form here. When you need a value from the user, ask for it in words.\n"
CANNOT_SHOW = (
    "\nThe page you are talking to cannot draw {things}. "
    "When you have data to show, write it as plain text: a short list or a markdown table.\n"
)

TOOL_WIDGET = {"show_chart": "chart", "show_table": "table", "show_stats": "stats", "ask_user": "text"}
THINGS = {"chart": "charts", "table": "tables", "stats": "number cards"}


def hidden_tools(usable: set[str]) -> set[str]:
    return {tool for tool, widget in TOOL_WIDGET.items() if widget not in usable}


def system_prompt(level: str, config: WidgetConfig | None = None) -> str:
    """The prompt for a page at this level, with this config. Everything allowed: the original text."""
    usable = effective(level, config or WidgetConfig())
    if level == "none":
        return GENERAL + NOTE_NONE
    parts = [GENERAL]
    if "text" in usable:
        parts.append(ASK_USER)
        if CHOICE_WIDGETS & usable:
            parts.append(OPTIONS)
        parts.append(ANSWER)
    if "chart" in usable:
        parts.append(CHART)
    data_lines = [line for widget, line in (("table", TABLE), ("stats", STATS)) if widget in usable]
    if data_lines:
        parts.append("".join(data_lines) + FROM_A_TOOL)
    parts += [OTHER_UI, SNIPPET]
    missing = [THINGS[w] for w in ("chart", "table", "stats") if w not in usable]
    if missing:
        parts.append(CANNOT_SHOW.format(things=_listed(missing)))
    if "text" not in usable:
        parts.append(NO_FORMS)
    return "".join(parts)


def _listed(things: list[str]) -> str:
    return things[0] if len(things) == 1 else ", ".join(things[:-1]) + " or " + things[-1]


SYSTEM_PROMPT = system_prompt("all")


class PageSupport(AgentMiddleware):
    """Per turn: hide the tools that need a widget the page cannot draw or the config forbids, and swap in the
    matching prompt. Which widget draws a form field is decided later, inside the ask_user tool."""

    def _narrow(self, request):
        context = getattr(request.runtime, "context", None)
        level = tier(getattr(context, "catalogs", None))
        config = getattr(context, "widgets", None) or load_widget_config()
        hidden = hidden_tools(effective(level, config))
        prompt = system_prompt(level, config)
        if not hidden and prompt == SYSTEM_PROMPT:
            return request
        tools = [t for t in request.tools if (getattr(t, "name", None) or t["name"]) not in hidden]
        swapped = request.system_message.text.replace(SYSTEM_PROMPT, prompt)
        return request.override(tools=tools, system_message=SystemMessage(content=swapped))

    def wrap_model_call(self, request, handler):
        return handler(self._narrow(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._narrow(request))
