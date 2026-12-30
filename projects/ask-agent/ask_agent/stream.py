"""Turn what the graph streams into the port's events, while the turn is still running.

The graph (LangGraph "v2" stream parts) tells us three things we care about:
- `messages`: the model's words as it writes them, the names of the tools it starts to call, and, when the bundle
  asked for it, a summary of its reasoning (`additional_kwargs["reasoning_content"]`, see `ask_agent.llm`);
- `tasks`: a step started. When the model starts a step the user is waiting on it, so the page is told "Thinking…",
  or the line for the step after a tool (and a tool line from the step before does not stay on screen, stale).
  When the widgets end the turn there is no model step, so nothing is left hanging after them;
- `updates`: a node finished. When the tools node finished, its results are in, and a tool that
  built a widget handed it over as an artifact, so the widget can go to the page right away.

A model that writes A2UI as text (the A2UI guide is off by default) puts it between `<a2ui>` tags.
That part is held back from the words: it is checked first, and sent after the turn only if it is fine.
"""

import json
import time
from collections.abc import Callable
from typing import Any

from a2ui.core import A2uiError
from a2ui.parser import A2uiPart
from langchain_core.messages import AIMessage, AIMessageChunk

from ask_agent import atoui
from ask_agent.port import A2uiEvent, Event, ReasoningDelta, StatusEvent, SubagentFinished, SubagentStarted, TextDelta, ToolCall, ToolResult
from ask_agent.progress import ToolLabel, detail_from_args
from ask_agent.reply import as_dict

THINKING = "Thinking…"
# The line for a model step that comes after a tool step. WHY it is not "Thinking…" again: the page keeps the
# finished steps in a short list, and a second "Thinking…" would read as a repeat, when this step is a different
# wait (the model reading the tool's result). It is not "Writing the answer…" because the step may instead call
# another tool (a chart after the data), and a line that is sometimes wrong is worse than a vaguer true one.
AFTER_TOOLS = "Putting the answer together…"
# How long a tool call's line waits for its detail (see `TurnStream._call_line`) before it is shown plain. The detail is
# usually written within a fraction of a second of the tool's name, so this only matters for a call whose detail comes
# late, such as a long argument written before it: the user should not stare at "Thinking…" while that is written.
DETAIL_PATIENCE = 1.5  # seconds
MAX_QUESTION = 240  # characters of what a sub-agent was asked that are sent on; the model can write a whole page
MAX_ARGS = 1000  # characters of a tool call's arguments that are sent on
MAX_RESULT = 2000  # characters of what a tool gave back that are sent on


def _cut(text: str, limit: int) -> str:
    """`text`, or its first `limit - 1` characters and an ellipsis, so a long result cannot flood the page."""
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def status_for(tool_name: str, labels: dict[str, ToolLabel] | None = None, detail: str | None = None) -> str:
    """The line for a tool call: its own label (with the detail after a colon), else "Using <name>…"."""
    label = (labels or {}).get(tool_name)
    if label is None:
        return f"Using {tool_name}…"
    return f"{label.text}: {detail}…" if detail else f"{label.text}…"


class TurnStream:
    """Feed it the graph's stream parts one by one; it returns the events to send now.

    `show_text=False` is for a retry: the words were already shown, so only the form is wanted again.
    `labels` are the tools' own status labels; `progress=False` drops what tools report about themselves.
    `tool_calls=False` sends nothing about tool calls, and `tool_results=False` sends the calls but not what they gave back.
    """

    def __init__(
        self,
        show_text: bool = True,
        labels: dict[str, ToolLabel] | None = None,
        progress: bool = True,
        tool_calls: bool = True,
        tool_results: bool = True,
        *,
        clock: Callable[[], float] = time.monotonic,
        patience: float = DETAIL_PATIENCE,
    ) -> None:
        self.show_text = show_text
        self.labels = labels or {}
        self.progress = progress
        self.tool_calls = tool_calls
        self.tool_results = tool_results
        self._called: set[str] = set()  # tool call ids already reported, so a replayed step does not report them twice
        self._clock = clock  # only to tell how long a call has waited for its detail; tests move it by hand
        self._patience = patience
        self._since: dict[tuple[str, int], float] = {}  # (message id, tool call index) -> when its name arrived
        self._names: dict[tuple[str, int], str] = {}  # (message id, tool call index) -> tool name
        self._args: dict[tuple[str, int], Any] = {}  # ... -> the arguments written so far (text, or a dict)
        self._announced: set[tuple[str, int]] = set()  # calls whose line has been sent: each call gets one line
        self.said: dict[str, str] = {}  # message id -> the words shown for it
        self._reasoned: set[str] = set()  # message ids whose reasoning has been sent, so a whole copy is not sent twice
        self._streams: dict[str, Any] = {}  # message id -> the A2UI reader for that message
        self._held: dict[str, list[dict]] = {}  # message id -> A2UI wire messages held back
        self._errors: dict[str, str] = {}  # message id -> why its A2UI text was not valid
        self._order: list[str] = []  # tool call ids, in the order the model made them
        self._done: dict[str, Event | None] = {}  # finished tool call id -> the widget it built, if any
        self._tools_ran = False  # a tools step has started in this turn, so the next model step is the one after it
        self._last: str | None = None  # the last message the main agent wrote: its A2UI is the turn's A2UI
        self._runs: dict[str, str] = {}  # sub-agent run -> its name, for every run that has been announced
        self._asked: dict[str, tuple[str, str]] = {}  # sub-agent run -> (the call that asked it, what it was asked)
        self._run_of: dict[str, str | None] = {}  # message id -> the sub-agent run that wrote it (None: the main agent)

    def feed(self, part: dict) -> list[Event]:
        if part["type"] == "messages":
            # `ns` says where the part came from: empty for the main agent, and for a sub-agent working inside a tool
            # call the run it is in (the last segment, unique for that invocation; the one before it is its parent).
            # Its words are shown, marked with that run. Only the main agent's words and forms are the turn's answer.
            ns = tuple(part.get("ns") or ())
            return self._words(*part["data"], run=ns[-1] if ns else None, parent=ns[-2] if len(ns) > 1 else None)
        if part["type"] == "updates":
            return self._widgets(part["data"], self._known(part))
        if part["type"] == "custom":  # what a tool reported about itself (see progress.report_progress)
            data = part["data"]
            text = data.get("progress") if isinstance(data, dict) else None
            return [StatusEvent(text.strip(), "update", self._known(part))] if self.progress and isinstance(text, str) and text.strip() else []
        if part["type"] == "tasks":
            task = part["data"]
            started = "input" in task  # a finished task carries its result instead
            if started and task.get("name") == "tools":
                self._tools_ran = True
                self._remember_questions(task)
                return self._announce_waiting() + self._report_calls(task, self._known(part))  # the model's step is over: no detail is coming for these calls
            if started and task.get("name") == "model":
                return [StatusEvent(AFTER_TOOLS if self._tools_ran else THINKING, "model", self._known(part))]
            return []
        return []

    def finish(self) -> list[Event]:
        events = self._announce_waiting()
        for mid in list(self._streams):  # every message's reader is closed here, none sooner, see `_words`
            events += self._close(mid)
        for call_id in self._order:  # a call that never finished (a paused run) no longer holds the others back
            if self._done.get(call_id):
                events.append(self._done[call_id])
        self._order, self._done = [], {}
        events += [SubagentFinished(run) for run in self._runs]  # the turn is over, so every run is
        return events

    def _report_calls(self, task: dict, run: str | None) -> list[Event]:
        """The calls of a tools step, for the page's list of tool calls. The step's input is the calls themselves, with
        their final arguments, so nothing has to be put together from the model's pieces."""
        if not self.tool_calls:
            return []
        given = task.get("input")
        out: list[Event] = []
        for item in given if isinstance(given, list) else [given]:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not isinstance(item.get("id"), str):
                continue
            if item["id"] in self._called:
                continue
            self._called.add(item["id"])
            out.append(ToolCall(item["id"], item["name"], _cut(json.dumps(item.get("args") or {}, ensure_ascii=False, default=str), MAX_ARGS), run))
        return out

    def _remember_questions(self, task: dict) -> None:
        """A tools step that asks a sub-agent: keep the call and what it asks, for when that run starts.

        WHY: two runs of one sub-agent have the same name, so a page cannot tell them apart or say what each was
        asked. LangGraph starts the tools step before the sub-agent says anything, and the sub-agent's run id is
        `tools:<this step's id>`, so the link is exact: no guessing from the order of messages. The step's input is
        the tool call (`name`, `args`, `id`); for the `task` tool the args hold the question as `description`."""
        given = task.get("input")
        for item in given if isinstance(given, list) else [given]:
            if not isinstance(item, dict) or item.get("name") != "task" or not isinstance(item.get("args"), dict):
                continue
            question = item["args"].get("description")
            if isinstance(question, str) and question.strip() and isinstance(item.get("id"), str) and task.get("id"):
                text = question.strip()
                self._asked[f"tools:{task['id']}"] = (item["id"], text if len(text) <= MAX_QUESTION else text[: MAX_QUESTION - 1].rstrip() + "…")

    def _known(self, part: dict) -> str | None:
        """The sub-agent run a part came from, once that run has been announced; None for the main agent. A run is
        announced by its first message, which names it, so a line that comes before that is shown as the main agent's."""
        ns = part.get("ns") or ()
        return ns[-1] if ns and ns[-1] in self._runs else None

    def held(self) -> list[dict]:
        """The A2UI the last message of the turn wrote as text."""
        return self._held.get(self._last, [])

    def problem(self) -> str | None:
        """Why the last message's A2UI text was not valid, if it was not."""
        return self._errors.get(self._last)

    # -- the model's words ------------------------------------------------------------

    def _words(self, message: Any, metadata: dict, run: str | None = None, parent: str | None = None) -> list[Event]:
        if not isinstance(message, AIMessage):  # LangGraph also hands over finished tool messages here
            return []
        mid = message.id
        whole = not isinstance(message, AIMessageChunk)  # a model that does not stream sends one whole message
        if whole and mid in self._streams:
            return []
        # WHY a message's reader is not closed when another message starts: pieces of different messages can arrive
        # mixed (two sub-agents writing at once), and a closed reader refuses the next piece of its message, which
        # used to end the whole run. Each message keeps its reader until the turn is over (`finish`).
        events: list[Event] = []
        if run is not None and run not in self._runs:
            self._runs[run] = metadata.get("lc_agent_name") or "sub-agent"
            call, question = self._asked.get(run, (None, None))
            events.append(SubagentStarted(run, self._runs[run], parent, call, question))
        self._run_of[mid] = run
        if run is None:
            self._last = mid
        events += self._reasoning(mid, message, whole)
        calls = message.tool_call_chunks if not whole else [{**c, "index": i} for i, c in enumerate(message.tool_calls)]
        for call in calls:
            events += self._call_line(mid, call)
        events += self._announce_overdue()  # a chunk of any call is the moment to notice that another has waited too long
        if message.text:
            events += self._feed(mid, message.text)
        return events

    def _reasoning(self, mid: str, message: AIMessage, whole: bool) -> list[Event]:
        """The reasoning summary in this message or chunk, as its own event. It is never held back, never counted as
        words, and never read as A2UI. A provider that sends something other than text here is ignored, not trusted."""
        text = message.additional_kwargs.get("reasoning_content")
        if not isinstance(text, str) or not text or (whole and mid in self._reasoned):
            return []
        self._reasoned.add(mid)
        return [ReasoningDelta(mid, text, self._run_of.get(mid))]

    def _call_line(self, mid: str, call: dict) -> list[Event]:
        """The status line for one tool call. Each call gets one line, whatever kind of tool it is.

        A tool whose label shows a detail (the chart's title, the sub-agent's name) is announced when that detail
        is complete, not when its name first arrives: announcing the name and then the name with its detail would
        be two lines for one call, and the page keeps each line as a step. If the detail never comes, the call is
        announced plain when the model's step ends (`_announce_waiting`), or sooner if it has waited longer than
        `DETAIL_PATIENCE` (`_announce_overdue`). A tool without a detail is announced as soon as its name is known.

        The arguments arrive in pieces, so they are collected per (message, call index): parallel calls in one
        message must not mix. With a provider that streams arguments, the line for a tool with a detail shows when
        the detail is written, not when the name arrives; the model's own "Thinking…" covers the wait until then."""
        key = (mid, call.get("index") or 0)
        if call.get("name") and key not in self._names:
            self._names[key] = call["name"]
            self._args[key] = ""
            self._since[key] = self._clock()
            if call.get("id"):
                self._order.append(call["id"])
        if key not in self._names:
            return []
        args = call.get("args")
        if isinstance(args, dict):
            self._args[key] = args
        elif isinstance(args, str) and isinstance(self._args[key], str):
            self._args[key] += args
        if key in self._announced:
            return []
        label = self.labels.get(self._names[key])
        if label and label.detail:
            detail = detail_from_args(self._args[key], label.detail)
            if detail is None:
                return []  # wait: the detail is not complete yet
            return self._announce(key, detail)
        return self._announce(key, None)

    def _announce(self, key: tuple[str, int], detail: str | None) -> list[Event]:
        self._announced.add(key)
        kind = "subagent" if self._names[key] == "task" else "tool"  # "task" is the tool a Deep Agent asks a sub-agent with
        return [StatusEvent(status_for(self._names[key], self.labels, detail), kind, self._run_of.get(key[0]))]

    def _announce_overdue(self) -> list[Event]:
        """Announce, plain, the calls that have waited for their detail longer than the patience allows. There is no
        timer: this is checked when the next chunk arrives, and while a model writes long arguments chunks arrive
        all the time. With a burst of everything at once there is no wait to fill."""
        now = self._clock()
        events: list[Event] = []
        for key in self._names:
            if key not in self._announced and now - self._since[key] >= self._patience:
                events += self._announce(key, None)
        return events

    def _announce_waiting(self) -> list[Event]:
        """Announce, plain, every call still waiting for a detail. The model's step is over, so none is coming."""
        events: list[Event] = []
        for key in self._names:
            if key not in self._announced:
                events += self._announce(key, None)
        return events

    def _reader(self, mid: str) -> Any:
        if mid not in self._streams:
            self._streams[mid] = atoui.gen.create_processor(atoui.caps).open_stream()
        return self._streams[mid]

    def _feed(self, mid: str, text: str) -> list[Event]:
        if mid in self._errors:
            return []
        try:
            return self._parts(mid, list(self._reader(mid).feed(text)))
        except A2uiError as exc:  # the text is not valid A2UI; nothing more of this message is read
            self._errors[mid] = str(exc)
            return []

    def _close(self, mid: str | None) -> list[Event]:
        if mid is None or mid not in self._streams or mid in self._errors:
            return []
        try:
            return self._parts(mid, list(self._streams[mid].close()))
        except A2uiError as exc:
            self._errors[mid] = str(exc)
            return []

    def _parts(self, mid: str, parts: list) -> list[Event]:
        events: list[Event] = []
        for part in parts:
            if isinstance(part, A2uiPart):
                self._held.setdefault(mid, []).extend(as_dict(m) for m in part.a2ui)
            elif part.text and self.show_text:
                self.said[mid] = self.said.get(mid, "") + part.text
                events.append(TextDelta(mid, part.text, self._run_of.get(mid)))
        return events

    # -- widgets built by tools ---------------------------------------------------------

    def _widgets(self, updates: dict[str, Any], run: str | None = None) -> list[Event]:
        """Tools run side by side and finish in any order, but the page should get the widgets in the order the
        model asked for them. So a widget waits until every call before it has finished."""
        events: list[Event] = []
        for node, update in updates.items():
            if node != "tools" or not isinstance(update, dict):
                continue
            for message in update.get("messages", []):
                if message.type != "tool":
                    continue
                artifact = getattr(message, "artifact", None)
                widget = A2uiEvent(artifact["a2ui"]) if isinstance(artifact, dict) and "a2ui" in artifact else None
                if self.tool_calls and self.tool_results and widget is None:  # a widget is its own result: the page draws it
                    events.append(ToolResult(message.tool_call_id, _cut(message.text, MAX_RESULT), run))
                if message.tool_call_id in self._order:
                    self._done[message.tool_call_id] = widget
                elif widget:
                    events.append(widget)
        while self._order and self._order[0] in self._done:
            widget = self._done.pop(self._order.pop(0))
            if widget:
                events.append(widget)
        return events
