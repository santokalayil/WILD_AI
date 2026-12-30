"""A form built in code, for asking the user for missing values.

The model only says which fields it needs (name and label). This code writes the A2UI
message, so the button always passes every field, every form gets its own surface id, and an
empty field blocks the button. Text from the model is put in as plain data, never into A2UI
source text, so quotes or brackets in a label cannot break the form.
"""

import uuid
from typing import Annotated, Any, Literal

from pydantic import BaseModel, StringConstraints, field_validator
from pydantic import Field as PydanticField

from ask_agent.catalog import custom
from ask_agent.port import ANSWER_EVENT, CANCEL_EVENT  # the names of the events the buttons send when clicked
from ask_agent.reply import CATALOG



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

    style: Literal["buttons", "chips", "dropdown"] | None = PydanticField(
        default=None,
        description=(
            "Only set this when the user asked for a particular style (for example 'show them as chips'). "
            "Otherwise leave it out: code picks how a choice is drawn. "
            "It is only a suggestion, and is ignored when the page cannot draw it or it does not fit."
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


CHOICE_KINDS = {"dropdown", "chips", "buttons"}


def _field_component(f: Field, kind: str) -> dict[str, Any]:
    """The input for one field: a dropdown, chips (a basic ChoicePicker) or a text box."""
    path = f"/form/{f.name}"
    checks = [_required(path, f"Please fill in: {f.label}")]
    if kind == "dropdown":
        select: dict[str, Any] = custom(
            {
                "id": f"field_{f.name}",
                "component": "Select",
                "label": f.label,
                "value": {"@path": path},
                "options": [{"label": o, "value": o} for o in f.options or []],
                "@checks": checks,
            }
        )
        if f.placeholder:
            select["placeholder"] = f.placeholder
        return select
    if kind == "chips":
        return {
            "id": f"field_{f.name}",
            "component": "ChoicePicker",
            "label": f.label,
            "variant": "mutuallyExclusive",
            "displayStyle": "chips",
            "options": [{"label": o, "value": o} for o in f.options or []],
            "value": {"@path": path},  # a list of the chosen values, one long here
        }  # no check here: it would show a red message before a pick; the submit button has the check
    return {
        "id": f"field_{f.name}",
        "component": "TextField",
        "label": f.label,
        "value": {"@path": path},
        "placeholder": f.placeholder,
        "variant": "shortText",
        "@checks": checks,
    }


def _other_components(f: Field) -> list[dict[str, Any]]:
    """A box to type another answer, with its own button, under a one-field choice."""
    path = f"/form/{f.name}_other"
    required = [_required(path, "Please type an answer")]
    return [
        {
            "id": "other_field",
            "component": "TextField",
            "label": "Or type another answer",
            "value": {"@path": path},
            "variant": "shortText",
        },  # no check here: it would show a red message before the user touches the box
        {"id": "other_label", "component": "Text", "text": "Use this answer"},
        {
            "id": "other_submit",
            "component": "Button",
            "child": "other_label",
            "variant": "default",
            "action": {"event": {"name": ANSWER_EVENT, "context": {f.name: {"@path": path}}}},
            "@checks": required,
        },
    ]


def build_form(
    title: str,
    fields: list[Field],
    widgets: dict[str, str] | None = None,
    other: bool = False,
    submit_label: str = "Continue",
    cancel_label: str | None = None,
) -> dict[str, Any]:
    """One `createSurface` message (A2UI v1.0) with an input per field and the buttons to submit it.

    `widgets` says how each field is drawn: text, dropdown, chips or buttons. Left out, a field with options
    is a dropdown and one without is a text box. Buttons (one per option, each sending its own value) need a
    form with one field. `other` adds a box to type another answer, for a one-field choice only.
    `cancel_label` adds a Skip button that sends `CANCEL_EVENT` with nothing, so the user can walk away from the
    question; it has no checks, so it works with the fields empty.
    A dropdown is the page's own `Select`; everything else is basic, and our own components are tagged."""
    if not fields:
        raise ValueError("a form needs at least one field")
    names = [f.name for f in fields]
    if len(set(names)) != len(names):
        raise ValueError("field names must be different from each other")
    kinds = {f.name: (widgets or {}).get(f.name) or ("dropdown" if f.options else "text") for f in fields}
    for f in fields:
        if kinds[f.name] in CHOICE_KINDS and not f.options:
            raise ValueError(f"{f.name}: a {kinds[f.name]} needs options")
    if "buttons" in kinds.values() and len(fields) != 1:
        raise ValueError("buttons need a form with one field")
    other = other and len(fields) == 1 and kinds[fields[0].name] != "text"

    components: list[dict[str, Any]] = [{"id": "title", "component": "Text", "text": title}]
    data: dict[str, Any] = {f.name: [] if kinds[f.name] == "chips" else "" for f in fields}
    if other:
        data[f"{fields[0].name}_other"] = ""

    if kinds[fields[0].name] == "buttons":
        f = fields[0]
        components.append({"id": "field_label", "component": "Text", "text": f.label})
        for i, option in enumerate(f.options or []):
            components += [
                {"id": f"option_{i}_label", "component": "Text", "text": option},
                {
                    "id": f"option_{i}",
                    "component": "Button",
                    "child": f"option_{i}_label",
                    "variant": "primary",
                    "action": {"event": {"name": ANSWER_EVENT, "context": {f.name: option}}},
                },
            ]
        components.append(
            {"id": "options", "component": "Row", "children": [f"option_{i}" for i in range(len(f.options or []))]}
        )
        children = ["title", "field_label", "options"]
    else:
        components += [_field_component(f, kinds[f.name]) for f in fields]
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
        ]
        children = ["title", *[f"field_{f.name}" for f in fields], "submit"]
    if other:
        components += _other_components(fields[0])
        children += ["other_field", "other_submit"]
    if cancel_label:
        components += [
            {"id": "cancel_label", "component": "Text", "text": cancel_label},
            {
                "id": "cancel",
                "component": "Button",
                "child": "cancel_label",
                "variant": "default",
                "action": {"event": {"name": CANCEL_EVENT}},
            },
        ]
        children.append("cancel")
    components += [
        {"id": "root", "component": "Card", "child": "root_child"},
        {"id": "root_child", "component": "Column", "children": children},
    ]
    return {
        "version": "1.0",
        "createSurface": {
            "surfaceId": f"ask-{uuid.uuid4().hex[:8]}",
            "catalogId": CATALOG.catalog_id,
            "components": components,
            "dataModel": {"form": data},
        },
    }
