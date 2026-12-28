"""A form built in code, for asking the user for missing values.

The model only says which fields it needs (name and label). This code writes the A2UI
message, so the button always passes every field, every form gets its own surface id, and an
empty field blocks the button. Text from the model is put in as plain data, never into A2UI
source text, so quotes or brackets in a label cannot break the form.
"""

import uuid
from typing import Annotated, Any

from pydantic import BaseModel, StringConstraints, field_validator
from pydantic import Field as PydanticField

from ask_agent.catalog import custom
from ask_agent.reply import CATALOG

ANSWER_EVENT = "user_answer"  # the name of the event the button sends when clicked


class Field(BaseModel):
    """One input in the form: a text box, or a dropdown when `options` is given."""

    name: str = PydanticField(
        pattern=r"^[a-z][a-z0-9_]{0,39}$",
        description="Short key for the answer, lowercase letters, digits and underscores, e.g. customer_name.",
    )
    label: str = PydanticField(min_length=1, max_length=80, description="What the user sees above the box.")
    placeholder: str = PydanticField(default="", max_length=80, description="Hint text inside the empty box.")
    options: (
        list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]] | None
    ) = PydanticField(
        default=None,
        min_length=1,
        max_length=50,
        description=(
            "Give this when you know every valid value (for example from a tool): the user then picks "
            "one from a dropdown. Leave it out for a free text box."
        ),
    )

    @field_validator("options")
    @classmethod
    def _different(cls, options: list[str] | None) -> list[str] | None:
        if options is not None and len(set(options)) != len(options):
            raise ValueError("options must be different from each other")
        return options


def _required(path: str, message: str) -> dict[str, Any]:
    return {"condition": {"@call": "required", "args": {"value": {"@path": path}}}, "message": message}


def build_form(title: str, fields: list[Field], submit_label: str = "Continue") -> dict[str, Any]:
    """One `createSurface` message (A2UI v1.0) with a text box (or dropdown) per field and a submit button.

    A dropdown is the page's own `Select` (the basic A2UI catalog has none; its ChoicePicker is a list of
    checkboxes or chips). It is tagged with our catalog; everything else in the form is basic."""
    if not fields:
        raise ValueError("a form needs at least one field")
    names = [f.name for f in fields]
    if len(set(names)) != len(names):
        raise ValueError("field names must be different from each other")

    components: list[dict[str, Any]] = [{"id": "title", "component": "Text", "text": title}]
    for f in fields:
        path = f"/form/{f.name}"
        checks = [_required(path, f"Please fill in: {f.label}")]
        if f.options:
            select: dict[str, Any] = custom(
                {
                    "id": f"field_{f.name}",
                    "component": "Select",
                    "label": f.label,
                    "value": {"@path": path},
                    "options": [{"label": o, "value": o} for o in f.options],
                    "@checks": checks,
                }
            )
            if f.placeholder:
                select["placeholder"] = f.placeholder
            components.append(select)
        else:
            components.append(
                {
                    "id": f"field_{f.name}",
                    "component": "TextField",
                    "label": f.label,
                    "value": {"@path": path},
                    "placeholder": f.placeholder,
                    "variant": "shortText",
                    "@checks": checks,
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
