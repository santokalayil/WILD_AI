"""Which widget draws what: decided in code from the data, what the page can draw and a config file.

The model only says what to ask (and the valid options when it knows them). It never picks a widget.
A widget is used only if the page can draw it and the config allows it, with fallbacks in this
order: buttons (few short options, one field), dropdown, chips, text box.
"""

import os
import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DEFAULT_FILE = Path(__file__).with_name("widgets.toml")

Widget = Literal["text", "dropdown", "buttons", "chips", "chart", "table", "stats"]
EVERYTHING: set[str] = {"text", "dropdown", "buttons", "chips", "chart", "table", "stats"}
BASIC_ONLY: set[str] = {"text", "buttons", "chips"}  # what the basic A2UI catalog can draw for us
CHOICE_WIDGETS = {"buttons", "chips", "dropdown"}


LEAN_COMPONENTS = ["Text", "Column", "Row", "Card", "Button", "TextField", "ChoicePicker", "CheckBox", "Divider", "Image", "List", "Icon"]
LEAN_FUNCTIONS = ["required", "regex", "length", "numeric", "email", "and", "or", "not", "formatString", "formatNumber", "openUrl"]


class WidgetConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allow: Literal["all"] | list[Widget] = "all"
    buttons_max_options: int = Field(default=3, ge=1)
    buttons_max_label_chars: int = Field(default=24, ge=1)
    allow_other: bool = True
    allow_cancel: bool = True  # a Skip button on every question, so the user can walk away from it
    allow_style_hint: bool = False  # honor the model's optional style hint; off, because it over-used it
    end_turn_after_widgets: bool = True  # no extra model call just to say a closing line after a widget
    tool_progress: bool = True  # show what a tool says about itself while it runs ("Found 6 months of sales")
    tool_calls: bool = True  # tell the page about each tool call: which tool, with what, and which agent made it
    tool_results: bool = True  # ... and what the tool gave back; off keeps the calls but not the data (needs tool_calls)
    hide_builtin_tools: bool = False  # hide Deep Agents' file and subagent tools: cheaper, but see widgets.toml
    a2ui_prompt: Literal["off", "lean", "full"] = "off"  # the A2UI writing guide: none, cut down, or everything
    a2ui_components: list[str] = Field(default_factory=lambda: list(LEAN_COMPONENTS))  # for "lean"
    a2ui_functions: list[str] = Field(default_factory=lambda: list(LEAN_FUNCTIONS))  # for "lean"


def load_widget_config(path: Path | str | None = None) -> WidgetConfig:
    """The config from `path`, else from ASK_WIDGETS_FILE, else the shipped default file."""
    chosen = Path(path) if path else Path(os.environ["ASK_WIDGETS_FILE"]) if os.environ.get("ASK_WIDGETS_FILE") else DEFAULT_FILE
    with chosen.open("rb") as handle:  # a missing file is an error, not a silent default
        return WidgetConfig.model_validate(tomllib.load(handle))


def effective(level: str, config: WidgetConfig) -> set[str]:
    """What may be used this turn: what the page can draw, and what the config allows."""
    page = {"all": EVERYTHING, "basic": BASIC_ONLY}.get(level, set())
    allowed = EVERYTHING if config.allow == "all" else set(config.allow)
    return page & allowed


def choose_widget(
    options: list[str] | None,
    fields_in_form: int,
    usable: set[str],
    config: WidgetConfig,
    hint: str | None = None,
) -> str:
    """The widget for one field. No options: a text box. Options: buttons, dropdown, chips, then text.

    `hint` is the model's optional suggestion. It is used only if the page can draw it, the config allows it
    and it fits (buttons need a one-field form, few options and short labels); otherwise the rule decides."""
    if not options:
        return "text"
    few = len(options) <= config.buttons_max_options and max(len(o) for o in options) <= config.buttons_max_label_chars
    fits_buttons = fields_in_form == 1 and few
    if hint in CHOICE_WIDGETS and hint in usable and (hint != "buttons" or fits_buttons):
        return hint
    if "buttons" in usable and fits_buttons:
        return "buttons"
    if "dropdown" in usable:
        return "dropdown"
    if "chips" in usable:
        return "chips"
    return "text"


def other_enabled(kind: str, fields_in_form: int, config: WidgetConfig) -> bool:
    """An 'other' box only for a one-field choice, because two fields share one submit button."""
    return config.allow_other and fields_in_form == 1 and kind in CHOICE_WIDGETS


def tier(catalogs: list[str] | None) -> str:
    """How much the page can draw. `catalogs` are names from `catalog_names`, or None if not said."""
    if catalogs is None:
        return "all"  # the page said nothing: behave as before
    if "basic" not in catalogs:
        return "none"  # our widgets sit inside the basic Card, Row and Column
    return "all" if "ask" in catalogs else "basic"
