"""Offer the model only what the page can draw and the config allows, fresh on every turn."""

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import SystemMessage

from ask_agent.bundle.parts import PromptParts
from ask_agent.guide import FULL, a2ui_guide
from ask_agent.widgets import CHOICE_WIDGETS, EVERYTHING, WidgetConfig, effective, load_widget_config, tier

# The prompt is cut into pieces: the bundle's persona and its own text, then these shared rules and the piece for each
# feature that is on. Nothing here names a domain: examples that belong to a client go in that bundle's prompt.md.
RULES = """When a tool needs a value you don't have, first try to get it with another tool.
If no tool can supply it, ask the user.
Never use placeholders or guess missing parameters in tool calls.
If you are unsure what the user means, ask before acting.

"""
# Only for a bundle that has sub-agents. Deep Agents' own `task` tool nudges the model to write a long instruction as the
# task, which is right for a sub-agent that reasons and wrong for one that takes exact input, and the model follows that
# nudge over the sub-agent's description. So the rule points the model back at the description, and says what to send.
SUBAGENTS = (
    "A sub-agent's description says what its task must contain. Write the task exactly the way that description asks: "
    "if it says the task is only some text or a value, send only that, with no instructions around it.\n\n"
)
ASK_USER = (
    "To ask the user for a value, call the ask_user tool once, with every field you need. Do not write forms yourself.\n"
    "When a request needs one specific item and the user has not named it in this message, "
    "ask which one with ask_user. Do not pick one from earlier messages, and do not show every item instead of asking.\n"
)
OPTIONS = (
    "If you know every valid value for a field (for example the names a list tool returns), "
    "pass them as that field's options, so the user picks one instead of typing. "
    "If a tool can list the valid values, call it first. "
    "If you do not know them, leave options out and the user types the value.\n"
)
ANSWER = (
    "Its result is the user's answer as JSON. "
    "A user message that is JSON with an 'action' key is also an answer to a form.\n"
)
# WHY the chart line says so much: told only "get numbers from a tool, never invent numbers", the model could not chart a
# story's made-up values, so it drew the graph as ASCII art in a code block even though the chart widget was there. So:
# a page that can draw charts always gets one, real data still comes from a tool and is never invented, and an openly
# illustrative chart may use made-up values if its title says so. A page that cannot draw charts keeps plain text.
CHART = (
    "To show numbers as a picture, call show_chart. Do not draw a chart or diagram as text (no ASCII art, no code block). "
    "Real data must come from a tool first, and never invent it. "
    "If the user asks for an illustrative or made-up chart (in a story, say), you may use made-up values, "
    "and the chart's title must say they are example data.\n"
)
# WHY the table line says so much: told only "call show_table", the model typed a markdown table for percentages it had
# worked out itself, because the tool said to use only what a tool returned. So rows worked out from a tool's data are
# allowed, and a markdown table is ruled out for a page that can draw one (a page that cannot still gets CANNOT_SHOW).
TABLE = (
    "To show rows of data, call show_table. Do not write a table in markdown. "
    "Rows may be worked out from what a tool returned (percentages, totals), but never invented. "
)
STATS = "To show a few headline numbers, call show_stats. "
FROM_A_TOOL = (
    "Get real data from a tool first. Made-up values are only for a table or number cards the user asks for as an example, "
    "and the title must say example data.\n"
)
# The general rule behind the lines above: a widget that fits is used, and never imitated in text. It names only the
# widgets this page can draw, so it cannot contradict CANNOT_SHOW, which allows text for the ones it cannot.
IMITATIONS = (
    ("chart", "ASCII art"),
    ("table", "markdown tables"),
    ("stats", "lists of headline numbers"),
    ("text", "hand-written forms"),
)
WIDGET_FIRST = "When a widget tool fits what you want to show or ask, call it instead of imitating it in text, such as {things}.\n"
ENDS_TURN = (
    "Drawing a chart, table or number cards will end your turn, so call every one you need in the same step, "
    "and write anything you want to tell the user in that same message.\n"
)
OTHER_UI = (
    'For any other UI you write, every surface is new: always use surface("new-unique-id") '
    "and never use update=true.\n\n"
)
SNIPPET = FULL  # the whole guide; what the model gets depends on the config's a2ui_prompt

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


# Deep Agents adds file and subagent tools of its own, which this agent never uses. Hiding them saves about a quarter
# of the prompt start, but the model then behaves differently: it stopped asking which customer was meant and showed
# a table instead. So they stay visible unless the config's `hide_builtin_tools` says otherwise.
UNUSED_BUILTINS = {"ls", "read_file", "write_file", "edit_file", "glob", "grep", "delete", "execute", "task"}


def hidden_tools(usable: set[str], hide_builtins: bool = False, keep: frozenset[str] = frozenset()) -> set[str]:
    """The tools to hide. `keep` names built-ins that must stay: `task` when the bundle has sub-agents."""
    hidden = {tool for tool, widget in TOOL_WIDGET.items() if widget not in usable}
    return hidden | (UNUSED_BUILTINS - keep) if hide_builtins else hidden


# What a prompt is built from when no bundle is given: a neutral persona, every widget, no sub-agents.
NEUTRAL = PromptParts(persona="You are an assistant.\n\n", client_text="", widgets=frozenset(EVERYTHING), keeps_subagent_tool=False)


def system_prompt(level: str, config: WidgetConfig | None = None, parts: PromptParts | None = None) -> str:
    """The prompt for a page at this level, with this config and this bundle's parts. A widget the bundle does not
    have is never mentioned, not even in a "the page cannot draw this" note."""
    config = config or WidgetConfig()
    parts = parts or NEUTRAL
    usable = effective(level, config) & parts.widgets
    own = parts.client_text.rstrip("\n") + "\n\n" if parts.client_text.strip() else ""
    head = parts.persona + RULES + (SUBAGENTS if parts.keeps_subagent_tool else "") + own
    if level == "none":
        return head + NOTE_NONE
    pieces = [head]
    imitations = [name for widget, name in IMITATIONS if widget in usable]
    if imitations:
        pieces.append(WIDGET_FIRST.format(things=_listed(imitations)))
    if "text" in usable:
        pieces.append(ASK_USER)
        if CHOICE_WIDGETS & usable:
            pieces.append(OPTIONS)
        pieces.append(ANSWER)
    if "chart" in usable:
        pieces.append(CHART)
    data_lines = [line for widget, line in (("table", TABLE), ("stats", STATS)) if widget in usable]
    if data_lines:
        pieces.append("".join(data_lines) + FROM_A_TOOL)
    if config.end_turn_after_widgets and {"chart", "table", "stats"} & usable:
        pieces.append(ENDS_TURN)
    guide = a2ui_guide(config)
    if guide:  # only when the model may write UI itself
        pieces += [OTHER_UI, guide]
    missing = [THINGS[w] for w in ("chart", "table", "stats") if w in parts.widgets and w not in usable]
    if missing:
        pieces.append(CANNOT_SHOW.format(things=_listed(missing)))
    if "text" in parts.widgets and "text" not in usable:
        pieces.append(NO_FORMS)
    return "".join(pieces)


def _listed(things: list[str]) -> str:
    return things[0] if len(things) == 1 else ", ".join(things[:-1]) + " or " + things[-1]


class PageSupport(AgentMiddleware):
    """Per turn: hide the tools that need a widget the page cannot draw or the config forbids, and swap in the
    matching prompt. Which widget draws a form field is decided later, inside the ask_user tool."""

    def __init__(self, parts: PromptParts | None = None) -> None:
        self.parts = parts or NEUTRAL
        self.base = system_prompt("all", None, self.parts)  # the text the agent was built with; swapped each turn
        self.keep = frozenset({"task"}) if self.parts.keeps_subagent_tool else frozenset()

    def _narrow(self, request):
        context = getattr(request.runtime, "context", None)
        level = tier(getattr(context, "catalogs", None))
        config = getattr(context, "widgets", None) or load_widget_config()
        hidden = hidden_tools(effective(level, config), config.hide_builtin_tools, self.keep)
        prompt = system_prompt(level, config, self.parts)
        tools = [t for t in request.tools if (getattr(t, "name", None) or t["name"]) not in hidden]
        swapped = request.system_message.text.replace(self.base, prompt)
        return request.override(tools=tools, system_message=SystemMessage(content=swapped))

    def wrap_model_call(self, request, handler):
        return handler(self._narrow(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._narrow(request))
