"""The shared features a bundle can switch on by name.

A feature is a tool the agent can use plus the widgets the page must be able to draw for it. A bundle's
`features` list picks from this registry; its own tools come from its `tools.py`. The prompt pieces for a feature
are chosen by the widgets it needs (see `page_support.system_prompt`), so turning a feature off removes its tool,
its prompt text and its "the page cannot draw this" note together.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from langchain_core.tools import BaseTool

from ask_agent.ask_chart import show_chart
from ask_agent.ask_user import ask_user
from ask_agent.ask_widgets import show_stats, show_table
from ask_agent.bundle.profile import BundleError


@dataclass(frozen=True)
class Feature:
    name: str
    tools: tuple[BaseTool, ...]
    widgets: frozenset[str]  # what the page must be able to draw (the widget names in `widgets.py`)


FEATURES: dict[str, Feature] = {
    feature.name: feature
    for feature in (
        Feature("ask_user", (ask_user,), frozenset({"text", "dropdown", "buttons", "chips"})),
        Feature("charts", (show_chart,), frozenset({"chart"})),
        Feature("tables", (show_table,), frozenset({"table"})),
        Feature("stats", (show_stats,), frozenset({"stats"})),
    )
}


def features_named(names: Sequence[str]) -> list[Feature]:
    """The features called `names`, in that order. An unknown name is an error that lists the valid ones."""
    unknown = [name for name in names if name not in FEATURES]
    if unknown:
        raise BundleError(f"unknown feature {unknown[0]!r}; the shared features are {', '.join(FEATURES)}")
    return [FEATURES[name] for name in names]
