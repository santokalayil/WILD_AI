from dataclasses import dataclass

from ask_agent.widgets import WidgetConfig


@dataclass
class SanContext:
    user_name: str
    catalogs: list[str] | None = None  # what the page can draw this turn, by name. None: not said
    widgets: WidgetConfig | None = None  # which widgets may be used. None: the default config file
