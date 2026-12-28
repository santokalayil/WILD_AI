from dataclasses import dataclass


@dataclass
class SanContext:
    user_name: str
    catalogs: list[str] | None = None  # what the page can draw this turn, by name. None: not said
