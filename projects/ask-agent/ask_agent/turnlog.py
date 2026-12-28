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


def describe_usage(messages: list[Any]) -> str:
    """Tokens and cost of this turn's model calls, and how much of the input came from the prompt cache.

    Only counts and money, never text. A low `cached` share on a warm session means something in the
    start of the request changed (see tests/test_prompt_start.py).
    """
    start = max((i for i, m in enumerate(messages) if m.type == "human"), default=-1) + 1
    replies = [m for m in messages[start:] if m.type == "ai"]
    reported = [m for m in replies if m.usage_metadata]
    if not reported:
        return f"usage calls={len(replies)} not reported"
    total = {"input": 0, "cached": 0, "written": 0, "output": 0}
    cost = 0.0
    for m in reported:
        usage = m.usage_metadata
        details = usage.get("input_token_details") or {}
        total["input"] += usage.get("input_tokens", 0)
        total["cached"] += details.get("cache_read", 0)
        total["written"] += details.get("cache_creation", 0)
        total["output"] += usage.get("output_tokens", 0)
        cost += (m.response_metadata or {}).get("response_cost") or 0.0
    share = round(100 * total["cached"] / total["input"]) if total["input"] else 0
    return (
        f"usage calls={len(replies)} input={total['input']} cached={total['cached']} ({share}%) "
        f"written={total['written']} output={total['output']} cost=${cost:.6f}"
    )
