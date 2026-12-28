"""The ask_user tool: pause the run, show a form built in code, continue with the answer.

The model only says which fields it needs. Code builds the form (so the button is always
wired to the fields) and `interrupt` pauses the run. The click is checked against a schema
made from the same fields, so an empty or unknown answer is rejected before the model sees it.
"""

import json
from typing import Annotated, Literal

from langchain_core.tools import tool
from langgraph.types import interrupt
from pydantic import ConfigDict, StringConstraints, create_model
from pydantic import Field as PydanticField

from ask_agent.ask_form import Field as FormField
from ask_agent.ask_form import build_form

Answer = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def answer_model(fields: list[FormField]):
    """A model of the expected answer: every field is a non-empty string, nothing else.
    A dropdown field must be one of its options."""
    return create_model(
        "UserAnswer",
        __config__=ConfigDict(extra="forbid"),
        **{f.name: (Literal[tuple(f.options)] if f.options else Answer, ...) for f in fields},
    )


@tool
def ask_user(
    title: str,
    fields: Annotated[list[FormField], PydanticField(min_length=1, max_length=6)],
) -> str:
    """Ask the user for values you need and cannot get from another tool.

    Say which fields you need. A form is shown to the user and the run waits for the answer.
    Returns the answer as JSON, with one value per field name.
    """
    answer = interrupt(
        {"a2ui": [build_form(title, fields)]},
        response_schema=answer_model(fields),
    )
    return json.dumps(answer.model_dump())
