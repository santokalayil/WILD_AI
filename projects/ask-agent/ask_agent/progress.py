"""Progress lines that no code has to hard-code per tool.

Three sources, all optional, so a tool you add later shows a sensible line without a change here:
- the tool carries its own label (`@labeled("Drawing a chart", detail="title")`); a tool without one gets
  "Using <name>…";
- the detail named by the label is read from the tool call's arguments while the model is still writing
  them, and shown once its text is complete ("Drawing a chart: Sajan sales…");
- the tool itself can say what it is doing while it runs (`report_progress`). That one has a switch,
  `tool_progress` in the config file.
"""

import json
import re
from dataclasses import dataclass
from typing import Any

from langgraph.config import get_stream_writer

# WHY this module exists: the first version had one hard-coded line per tool name in stream.py. That does not
# work for an agent that is given other tools and other goals later, because every new tool would need a code
# change here. So the knowledge lives with the tool, and the reader only looks it up. (MCP, which we do not use,
# has the same idea: its tool `title` is a display name that travels with the tool definition.)

MAX_DETAIL = 60  # characters of a detail shown in the status line; a status line is one short line, not a sentence


@dataclass(frozen=True)
class ToolLabel:
    text: str  # "Drawing a chart"; the ellipsis is added when the line is built
    detail: str | None = None  # the name of an argument whose text is shown after the label


def labeled(text: str, detail: str | None = None):
    """Give a tool its status label. Put it above `@tool`.

    The label lives in the tool's `metadata`, not `extras`: extras can be sent on to the model provider.
    (`@tool(...)` has no `metadata` argument, so it is set on the finished tool; that is why this is a decorator.)"""

    def apply(tool: Any) -> Any:
        tool.metadata = {**(tool.metadata or {}), "status": text, "status_detail": detail}
        return tool

    return apply


def labels_of(tools: list[Any]) -> dict[str, ToolLabel]:
    """The label of every tool that carries one, by tool name."""
    labels: dict[str, ToolLabel] = {}
    for tool in tools:
        metadata = getattr(tool, "metadata", None) or {}
        if metadata.get("status"):
            labels[tool.name] = ToolLabel(metadata["status"], metadata.get("status_detail"))
    return labels


def _clip(text: str) -> str | None:
    text = text.strip()
    if not text:
        return None
    return text if len(text) <= MAX_DETAIL else text[: MAX_DETAIL - 1].rstrip() + "…"


def detail_from_args(args: Any, key: str) -> str | None:
    """The text of argument `key` once it is complete, else None.

    `args` is the dict of a whole call, or the JSON text written so far. A string value is complete when its
    closing quote has arrived: half a word is never shown. (Partial-JSON parsers hand back half a string, and
    drop a key that is cut in half, so they cannot tell a finished value from an unfinished one.)

    The first match wins, so a same-named key inside a nested value could be mistaken for it. The labelled
    argument is a top-level text such as `title`, which the model writes early, so this has not mattered."""
    if isinstance(args, dict):
        value = args.get(key)
        return _clip(value) if isinstance(value, str) else None
    if not isinstance(args, str) or not args:
        return None
    found = re.search(r'"' + re.escape(key) + r'"\s*:\s*"((?:[^"\\]|\\.)*)"', args)
    if not found:
        return None
    try:
        return _clip(json.loads(f'"{found.group(1)}"'))
    except ValueError:  # an escape that is cut in half or not valid
        return None


def report_progress(text: str) -> None:
    """Called from inside a tool: tell the user what it is doing now.

    It reaches the page only if the agent streams custom data (the `tool_progress` switch). Outside a graph
    run, or with the switch off, it does nothing. Outside a run LangGraph raises RuntimeError (no config at
    all) or KeyError (a config but no runtime, as when a tool is called directly in a test); both are fine."""
    try:
        writer = get_stream_writer()
    except (RuntimeError, KeyError):  # not inside a graph run: no config at all, or a config without a runtime
        return
    writer({"progress": text})
