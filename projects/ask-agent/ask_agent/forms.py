"""Check the forms the model writes, so a button that sends nothing never reaches the page.

The model writes a form, but nothing makes it wire the submit button to its fields. A button
whose event context is empty sends an empty answer when clicked, so the agent asks again
and again. These checks catch that before the form is sent.
"""

from typing import Any

from ask_agent.port import A2uiEvent, Event

# Components that hold a value the user enters.
_INPUTS = {"TextField", "CheckBox", "ChoicePicker", "Select", "Slider", "DateTimeInput"}


class FormRejected(Exception):
    """The model wrote a form that cannot work, even after being told what was wrong."""


def _path(value: Any) -> str | None:
    if isinstance(value, dict) and isinstance(value.get("@path"), str):
        return value["@path"]
    return None


def _problems_in(message: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    for kind in ("createSurface", "updateComponents"):
        body = message.get(kind)
        if not isinstance(body, dict) or not body.get("components"):
            continue
        components = body["components"]
        surface = body.get("surfaceId")
        inputs = [p for c in components if c.get("component") in _INPUTS and (p := _path(c.get("value")))]
        if not inputs:
            continue
        events = [
            (c.get("action") or {}).get("event")
            for c in components
            if c.get("component") == "Button" and (c.get("action") or {}).get("event")
        ]
        if not events:
            problems.append(f'surface "{surface}" has an input bound to {inputs[0]} but no button that submits it')
            continue
        passed = {_path(v) for event in events for v in (event.get("context") or {}).values()}
        for path in inputs:
            if path not in passed:
                problems.append(
                    f'surface "{surface}": no button event context passes the input bound to {path}'
                )
    return problems


def form_problems(events: list[Event]) -> list[str]:
    """What is wrong with the forms in a reply. An empty list means they are fine."""
    problems: list[str] = []
    for event in events:
        if isinstance(event, A2uiEvent):
            problems.extend(_problems_in(event.message))
    return problems


def retry_message(problems: list[str]) -> str:
    """What to tell the model when its reply was rejected."""
    listed = "\n".join(f"- {p}" for p in problems)
    return (
        "The form in your last reply was rejected, so the user has not seen it:\n"
        f"{listed}\n\n"
        "The user has already read the words of that reply, so do not write them again. Reply with "
        "only the corrected form. A submit button must pass the value of every input in its event "
        'context, for example: Button(label, "primary", Event("submit_name", {name: $/form/name})), '
        "where $/form/name is the path the input is bound to."
    )
