"""The ask_user tool: pause the run, show a form built in code, continue with the answer.

The model only says which fields it needs (and the valid options when it knows them). Code picks the
widget for each field from the data, what the page can draw and the widget config, builds the form
(so every button is wired to its field) and `interrupt` pauses the run. The click is checked against a
schema made from the same fields, so an empty or unknown answer is rejected before the model sees it.
"""

import json
from typing import Annotated, Any, Literal

from langchain.tools import ToolRuntime
from langchain_core.tools import tool
from langgraph.types import interrupt
from pydantic import BeforeValidator, ConfigDict, StringConstraints, create_model
from pydantic import Field as PydanticField

from ask_agent.ask_form import Field as FormField
from ask_agent.ask_form import build_form
from ask_agent.progress import labeled
from ask_agent.context import SanContext
from ask_agent.widgets import choose_widget, effective, load_widget_config, other_enabled, tier

Answer = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def _one(value: Any) -> Any:
    """Chips answer with a list of one; every other widget answers with the value itself."""
    return value[0] if isinstance(value, list) and len(value) == 1 else value


def answer_model(fields: list[FormField], kinds: dict[str, str] | None = None, other: bool = False):
    """A model of the expected answer: every field is a non-empty string, nothing else.
    A choice must be one of its options, unless the form has an 'other' box or the field is a text box."""

    def type_of(f: FormField):
        kind = (kinds or {}).get(f.name) or ("dropdown" if f.options else "text")
        if f.options and kind in ("dropdown", "chips", "buttons") and not other:
            return Annotated[Literal[tuple(f.options)], BeforeValidator(_one)]
        return Annotated[Answer, BeforeValidator(_one)]

    return create_model(
        "UserAnswer",
        __config__=ConfigDict(extra="forbid"),
        **{f.name: (type_of(f), ...) for f in fields},
    )


@labeled("Preparing a question", detail="title")
@tool
def ask_user(
    title: str,
    fields: Annotated[list[FormField], PydanticField(min_length=1, max_length=6)],
    runtime: ToolRuntime[SanContext],
) -> str:
    """Ask the user for values you need and cannot get from another tool.

    Say which fields you need. A form is shown to the user and the run waits for the answer.
    Returns the answer as JSON, with one value per field name.
    """
    context = runtime.context
    config = getattr(context, "widgets", None) or load_widget_config()
    usable = effective(tier(getattr(context, "catalogs", None)), config)
    kinds = {
        f.name: choose_widget(f.options, len(fields), usable, config, f.style if config.allow_style_hint else None)
        for f in fields
    }
    other = other_enabled(kinds[fields[0].name], len(fields), config)
    answer = interrupt(
        {"a2ui": [build_form(title, fields, kinds, other)]},
        response_schema=answer_model(fields, kinds, other),
    )
    return json.dumps(answer.model_dump())
