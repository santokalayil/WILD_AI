"""Offer the model only what the page said it can draw, fresh on every turn."""

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import SystemMessage

from ask_agent import atoui

# The prompt is cut into pieces that join back into the one text the agent always had.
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
DROPDOWN = (
    "If you know every valid value for a field (for example the customer names from list_customers), "
    "pass them as that field's options, so the user picks from a dropdown. "
    "If a tool can list the valid values, call it first. "
    "If you do not know them, leave options out and the user types the value.\n"
)
ANSWER = (
    "Its result is the user's answer as JSON. "
    "A user message that is JSON with an 'action' key is also an answer to a form.\n"
)
WIDGETS = """To show numbers as a picture, get them from a tool first, then call show_chart. Never invent numbers.
To show rows of data, call show_table. To show a few headline numbers, call show_stats. Get the data from a tool first.
"""
OTHER_UI = (
    'For any other UI you write, every surface is new: always use surface("new-unique-id") '
    "and never use update=true.\n\n"
)
SNIPPET = atoui.gen.create_processor(atoui.caps).prompt_snippet

# What to tell the model when the page cannot draw something.
NOTE_BASIC = (
    "\nThe page you are talking to cannot draw charts, tables or number cards. "
    "When you have data to show, write it as plain text: a short list or a markdown table. "
    "To ask for a value, still call ask_user: it gives the user a text box.\n"
)
NOTE_NONE = (
    "\nThe page you are talking to cannot draw forms or any other UI. "
    "Reply in plain text only. When you need a value from the user, ask for it in words.\n"
)

SYSTEM_PROMPT = GENERAL + ASK_USER + DROPDOWN + ANSWER + WIDGETS + OTHER_UI + SNIPPET

WIDGET_TOOLS = {"show_chart", "show_table", "show_stats"}
FORM_TOOLS = {"ask_user"}


def tier(catalogs: list[str] | None) -> str:
    """How much the page can draw. `catalogs` are names from `catalog_names`, or None if not said."""
    if catalogs is None:
        return "all"  # the page said nothing: behave as before
    if "basic" not in catalogs:
        return "none"  # our widgets sit inside the basic Card, Row and Column
    return "all" if "ask" in catalogs else "basic"


def system_prompt(level: str) -> str:
    if level == "basic":
        return GENERAL + ASK_USER + ANSWER + OTHER_UI + SNIPPET + NOTE_BASIC
    if level == "none":
        return GENERAL + NOTE_NONE
    return SYSTEM_PROMPT


def hidden_tools(level: str) -> set[str]:
    return {"all": set(), "basic": WIDGET_TOOLS, "none": WIDGET_TOOLS | FORM_TOOLS}[level]


def _level(runtime) -> str:
    context = getattr(runtime, "context", None)
    return tier(getattr(context, "catalogs", None))


class PageSupport(AgentMiddleware):
    """Per turn: hide the tools the page cannot show, and swap in the matching prompt."""

    def _narrow(self, request):
        level = _level(request.runtime)
        if level == "all":
            return request
        hidden = hidden_tools(level)
        tools = [t for t in request.tools if (getattr(t, "name", None) or t["name"]) not in hidden]
        text = request.system_message.text
        swapped = text.replace(system_prompt("all"), system_prompt(level))
        return request.override(tools=tools, system_message=SystemMessage(content=swapped))

    def wrap_model_call(self, request, handler):
        return handler(self._narrow(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._narrow(request))

    def _plain(self, request):
        """A form for a page without a dropdown: drop the options so the field is a text box."""
        call = request.tool_call
        if call["name"] != "ask_user" or _level(request.runtime) == "all":
            return request
        fields = [{k: v for k, v in f.items() if k != "options"} for f in call["args"].get("fields", [])]
        return request.override(tool_call={**call, "args": {**call["args"], "fields": fields}})

    def wrap_tool_call(self, request, handler):
        return handler(self._plain(request))

    async def awrap_tool_call(self, request, handler):
        return await handler(self._plain(request))
