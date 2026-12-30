from dataclasses import dataclass


@dataclass(frozen=True)
class PromptParts:
    """What a bundle contributes to the system prompt, kept apart from the shared rules."""

    persona: str  # "You are <name>, a helpful assistant.\n\n"
    client_text: str  # the bundle's prompt.md, or ""
    widgets: frozenset[str]  # the widgets of the enabled features; a widget outside it is never mentioned
    keeps_subagent_tool: bool  # True when the bundle has sub-agents: Deep Agents' `task` tool must stay visible
