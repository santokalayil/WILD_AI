"""A form built in code, for asking the user for missing values.

The model only says which fields it needs (name and label). This code writes the A2UI
message, so the button always passes every field, every form gets its own surface id, and an
empty field blocks the button. Text from the model is put in as plain data, never into A2UI
source text, so quotes or brackets in a label cannot break the form.
"""

import uuid
from typing import Any

from pydantic import BaseModel, Field as PydanticField

from ask_agent.reply import CATALOG

ANSWER_EVENT = "user_answer"  # the name of the event the button sends when clicked


class Field(BaseModel):
    """One text input in the form."""

    name: str = PydanticField(
        pattern=r"^[a-z][a-z0-9_]{0,39}$",
        description="Short key for the answer, lowercase letters, digits and underscores, e.g. customer_name.",
    )
    label: str = PydanticField(min_length=1, max_length=80, description="What the user sees above the box.")
    placeholder: str = PydanticField(default="", max_length=80, description="Hint text inside the empty box.")


def _required(path: str, message: str) -> dict[str, Any]:
    return {"condition": {"@call": "required", "args": {"value": {"@path": path}}}, "message": message}


def build_form(title: str, fields: list[Field], submit_label: str = "Continue") -> dict[str, Any]:
    """One `createSurface` message (A2UI v1.0) with a text box per field and a submit button."""
    if not fields:
        raise ValueError("a form needs at least one field")
    names = [f.name for f in fields]
    if len(set(names)) != len(names):
        raise ValueError("field names must be different from each other")

    components: list[dict[str, Any]] = [{"id": "title", "component": "Text", "text": title}]
    for f in fields:
        path = f"/form/{f.name}"
        components.append(
            {
                "id": f"field_{f.name}",
                "component": "TextField",
                "label": f.label,
                "value": {"@path": path},
                "placeholder": f.placeholder,
                "variant": "shortText",
                "@checks": [_required(path, f"Please fill in: {f.label}")],
            }
        )
    components += [
        {"id": "submit_label", "component": "Text", "text": submit_label},
        {
            "id": "submit",
            "component": "Button",
            "child": "submit_label",
            "variant": "primary",
            "action": {
                "event": {
                    "name": ANSWER_EVENT,
                    "context": {f.name: {"@path": f"/form/{f.name}"} for f in fields},
                }
            },
            "@checks": [_required(f"/form/{f.name}", f"Please fill in: {f.label}") for f in fields],
        },
        {"id": "root", "component": "Card", "child": "root_child"},
        {
            "id": "root_child",
            "component": "Column",
            "children": ["title", *[f"field_{f.name}" for f in fields], "submit"],
        },
    ]
    return {
        "version": "1.0",
        "createSurface": {
            "surfaceId": f"ask-{uuid.uuid4().hex[:8]}",
            "catalogId": CATALOG.catalog_id,
            "components": components,
            "dataModel": {"form": {f.name: "" for f in fields}},
        },
    }
