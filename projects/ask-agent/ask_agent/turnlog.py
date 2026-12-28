"""One-line descriptions of a turn's input and output, for the server log.

They show surface ids and which paths the fields and buttons are bound to, which is what
you need to debug forms, but never the text the user typed or the model wrote.
"""

from typing import Any

from ask_agent.port import parse_action


def _ref(value: Any) -> str:
    if isinstance(value, dict) and "@path" in value:
        return value["@path"]
    return repr(value)


def describe_request(message: str) -> str:
    """A click is described in full (name, surface, context); typed text only by its length."""
    action = parse_action(message)
    if action is None:
        return f"text ({len(message)} chars)"
    return f"action {action.get('name')} surface={action.get('surfaceId')} context={action.get('context')}"


def describe_catalogs(names: list[str] | None) -> str:
    """What the client said it can draw this turn: its catalogs, none, or that it sent nothing."""
    if names is None:
        return "catalogs=not sent"
    return f"catalogs={','.join(names)}" if names else "catalogs=none"


def describe_a2ui(message: dict[str, Any]) -> str:
    """The kind and surface of an A2UI wire message, plus each field's and button's bindings."""
    kind = next((key for key in message if key != "version"), "?")
    body = message.get(kind)
    body = body if isinstance(body, dict) else {}
    parts = [f"{kind} surface={body.get('surfaceId')}"]
    for component in body.get("components") or []:
        if component.get("component") == "TextField":
            parts.append(f"TextField value={_ref(component.get('value'))}")
        elif component.get("component") == "Button":
            event = (component.get("action") or {}).get("event") or {}
            context = {key: _ref(value) for key, value in (event.get("context") or {}).items()}
            parts.append(
                f"Button event={event.get('name')} context={context} checks={bool(component.get('@checks'))}"
            )
    return "; ".join(parts)


def describe_event_text(text: str) -> str:
    return f"text ({len(text)} chars)"
