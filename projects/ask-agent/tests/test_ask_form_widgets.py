"""Buttons, chips and the 'other' box in forms built in code."""

import pytest
from a2ui.utils import RendererState

from ask_agent.ask_form import ANSWER_EVENT, Field, build_form
from ask_agent.catalog import ASK_CATALOG
from ask_agent.forms import form_problems
from ask_agent.port import A2uiEvent
from ask_agent.reply import CATALOG

PICK = Field(name="customer_name", label="Customer", options=["Sajan", "kunjumon"])
FIELD = "customer_name"


def parts(message):
    body = message["createSurface"]
    return body, {c["id"]: c for c in body["components"]}


def accepted_by_basic_only(message):
    RendererState([CATALOG]).apply([message])  # no ask catalog: buttons and chips are basic components


def test_buttons_one_per_option_each_sending_its_own_value_and_no_submit_button():
    message = build_form("Who?", [PICK], widgets={FIELD: "buttons"})
    _, by_id = parts(message)
    buttons = [c for c in by_id.values() if c["component"] == "Button"]
    assert len(buttons) == 2 and "submit" not in by_id
    contexts = sorted(b["action"]["event"]["context"][FIELD] for b in buttons)
    assert contexts == ["Sajan", "kunjumon"]
    assert all(b["action"]["event"]["name"] == ANSWER_EVENT for b in buttons)
    assert by_id["options"]["component"] == "Row" and len(by_id["options"]["children"]) == 2
    accepted_by_basic_only(message)
    assert form_problems([A2uiEvent(message)]) == []


def test_button_labels_are_plain_data_not_source_text():
    tricky = Field(name="pick", label="Pick", options=['He said "hi"', "a ] b"])
    message = build_form("t", [tricky], widgets={"pick": "buttons"})
    _, by_id = parts(message)
    assert {c["text"] for c in by_id.values() if c["component"] == "Text"} >= {'He said "hi"', "a ] b"}
    accepted_by_basic_only(message)


def test_chips_are_a_basic_choice_picker_bound_to_a_list_with_one_submit_button():
    message = build_form("Who?", [PICK], widgets={FIELD: "chips"})
    body, by_id = parts(message)
    picker = by_id["field_customer_name"]
    assert picker["component"] == "ChoicePicker"
    assert picker["variant"] == "mutuallyExclusive" and picker["displayStyle"] == "chips"
    assert picker["options"] == [{"label": "Sajan", "value": "Sajan"}, {"label": "kunjumon", "value": "kunjumon"}]
    assert picker["value"] == {"@path": "/form/customer_name"}
    assert body["dataModel"]["form"]["customer_name"] == []  # a list, even for one pick
    assert by_id["submit"]["action"]["event"]["context"] == {FIELD: {"@path": "/form/customer_name"}}
    accepted_by_basic_only(message)
    assert form_problems([A2uiEvent(message)]) == []


def test_the_default_is_unchanged_options_make_a_dropdown_and_none_a_text_box():
    _, by_id = parts(build_form("t", [PICK, Field(name="city", label="City")]))
    assert by_id["field_customer_name"]["component"] == "Select"
    assert by_id["field_city"]["component"] == "TextField"


def test_buttons_in_a_form_with_two_fields_are_refused():
    with pytest.raises(ValueError, match="one field"):
        build_form("t", [PICK, Field(name="city", label="City")], widgets={FIELD: "buttons"})


def test_buttons_with_an_other_box_get_a_text_field_and_a_button_that_sends_what_was_typed():
    message = build_form("Who?", [PICK], widgets={FIELD: "buttons"}, other=True)
    body, by_id = parts(message)
    assert body["dataModel"]["form"] == {"customer_name": "", "customer_name_other": ""}
    assert by_id["other_field"]["value"] == {"@path": "/form/customer_name_other"}
    send = by_id["other_submit"]
    assert send["action"]["event"] == {"name": ANSWER_EVENT, "context": {FIELD: {"@path": "/form/customer_name_other"}}}
    check = send["@checks"][0]["condition"]
    assert check["@call"] == "required" and check["args"]["value"] == {"@path": "/form/customer_name_other"}
    accepted_by_basic_only(message)
    assert form_problems([A2uiEvent(message)]) == []


def test_chips_and_a_dropdown_also_get_an_other_box_next_to_their_own_submit():
    chips = build_form("t", [PICK], widgets={FIELD: "chips"}, other=True)
    _, by_id = parts(chips)
    assert "submit" in by_id and "other_field" in by_id and "other_submit" in by_id
    accepted_by_basic_only(chips)

    dropdown = build_form("t", [PICK], widgets={FIELD: "dropdown"}, other=True)
    _, by_id = parts(dropdown)
    assert by_id["field_customer_name"]["component"] == "Select" and "other_submit" in by_id
    RendererState([CATALOG, ASK_CATALOG]).apply([dropdown])
    assert form_problems([A2uiEvent(dropdown)]) == []


def test_a_text_box_or_a_form_with_two_fields_never_gets_an_other_box():
    _, by_id = parts(build_form("t", [Field(name="city", label="City")], other=True))
    assert "other_field" not in by_id
    _, by_id = parts(build_form("t", [PICK, Field(name="city", label="City")], other=True))
    assert "other_field" not in by_id


def test_the_other_box_shows_no_error_before_it_is_touched_but_its_button_stays_blocked():
    _, by_id = parts(build_form("t", [PICK], widgets={FIELD: "buttons"}, other=True))
    assert "@checks" not in by_id["other_field"]  # a check on the box itself shows a red message at once
    assert by_id["other_submit"]["@checks"]  # the button is disabled until something is typed


def test_the_chips_show_no_error_before_a_pick_but_continue_stays_blocked():
    _, by_id = parts(build_form("t", [PICK], widgets={FIELD: "chips"}))
    assert "@checks" not in by_id["field_customer_name"]  # a check on the picker shows a red message at once
    check = by_id["submit"]["@checks"][0]["condition"]
    assert check["@call"] == "required" and check["args"]["value"] == {"@path": "/form/customer_name"}
