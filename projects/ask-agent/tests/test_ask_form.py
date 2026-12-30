import pytest
from a2ui.utils import RendererState
from pydantic import ValidationError

from ask_agent.ask_form import ANSWER_EVENT, Field, build_form
from ask_agent.catalog import ASK_CATALOG, ASK_CATALOG_ID
from ask_agent.forms import form_problems
from ask_agent.port import CANCEL_EVENT, A2uiEvent
from ask_agent.reply import CATALOG

NAME = Field(name="customer_name", label="Customer name", placeholder="Enter the customer's name")


def parts(message):
    body = message["createSurface"]
    by_id = {c["id"]: c for c in body["components"]}
    return body, by_id, body["components"]


def test_builds_one_create_surface_message_for_v1_0():
    message = build_form("Customer lookup", [NAME])
    assert message["version"] == "1.0"
    body = message["createSurface"]
    assert body["catalogId"] == CATALOG.catalog_id
    assert body["dataModel"] == {"form": {"customer_name": ""}}


def test_every_form_gets_its_own_surface_id():
    assert build_form("t", [NAME])["createSurface"]["surfaceId"] != build_form("t", [NAME])["createSurface"]["surfaceId"]


def test_each_field_is_a_labelled_text_field_bound_to_its_own_path():
    _, by_id, _ = parts(build_form("t", [NAME, Field(name="city", label="City")]))
    assert by_id["field_customer_name"]["label"] == "Customer name"
    assert by_id["field_customer_name"]["value"] == {"@path": "/form/customer_name"}
    assert by_id["field_customer_name"]["placeholder"] == "Enter the customer's name"
    assert by_id["field_city"]["value"] == {"@path": "/form/city"}


def test_the_button_passes_every_field_in_its_event_context():
    _, by_id, _ = parts(build_form("t", [NAME, Field(name="city", label="City")]))
    event = by_id["submit"]["action"]["event"]
    assert event["name"] == ANSWER_EVENT
    assert event["context"] == {"customer_name": {"@path": "/form/customer_name"}, "city": {"@path": "/form/city"}}


def test_an_empty_field_blocks_the_button_and_shows_a_message_on_the_field():
    _, by_id, _ = parts(build_form("t", [NAME]))
    for component in (by_id["field_customer_name"], by_id["submit"]):
        check = component["@checks"][0]["condition"]
        assert check["@call"] == "required" and check["args"]["value"] == {"@path": "/form/customer_name"}


def test_the_form_passes_our_own_form_check():
    assert form_problems([A2uiEvent(build_form("t", [NAME, Field(name="city", label="City")]))]) == []


def test_the_sdk_accepts_the_message_for_the_basic_catalog():
    RendererState([CATALOG]).apply([build_form("t", [NAME])])


def test_text_from_the_model_stays_plain_data_even_with_quotes_and_brackets():
    nasty = 'He said "hi") ] }'
    _, by_id, _ = parts(build_form(nasty, [Field(name="x", label=nasty)]))
    assert by_id["title"]["text"] == nasty
    assert by_id["field_x"]["label"] == nasty


@pytest.mark.parametrize("name", ["Customer Name", "1abc", "", "a-b", "x" * 41])
def test_field_names_must_be_simple_identifiers(name):
    with pytest.raises(ValidationError):
        Field(name=name, label="L")


def test_at_least_one_field_and_no_duplicate_names():
    with pytest.raises(ValueError):
        build_form("t", [])
    with pytest.raises(ValueError):
        build_form("t", [NAME, NAME])


# ---- a field with a fixed list of options is a dropdown

PICK = Field(name="customer_name", label="Customer", options=["Sajan", "kunjumon"])


def test_a_field_with_options_is_a_select_bound_to_its_own_path():
    _, by_id, _ = parts(build_form("t", [PICK]))
    select = by_id["field_customer_name"]
    assert select["component"] == "Select"
    assert select["label"] == "Customer"
    assert select["value"] == {"@path": "/form/customer_name"}
    assert select["options"] == [{"label": "Sajan", "value": "Sajan"}, {"label": "kunjumon", "value": "kunjumon"}]


def test_every_form_defaults_to_the_basic_catalog_and_only_the_select_carries_ours():
    message = build_form("t", [PICK])
    assert message["createSurface"]["catalogId"] == CATALOG.catalog_id
    _, by_id, components = parts(message)
    assert by_id["field_customer_name"]["@catalogId"] == ASK_CATALOG_ID
    assert [c["id"] for c in components if "@catalogId" in c] == ["field_customer_name"]
    RendererState([CATALOG, ASK_CATALOG]).apply([message])
    assert build_form("t", [NAME])["createSurface"]["catalogId"] == CATALOG.catalog_id


def test_an_unselected_select_blocks_the_button_like_an_empty_text_box():
    _, by_id, _ = parts(build_form("t", [PICK]))
    for component in (by_id["field_customer_name"], by_id["submit"]):
        check = component["@checks"][0]["condition"]
        assert check["@call"] == "required" and check["args"]["value"] == {"@path": "/form/customer_name"}
    assert by_id["submit"]["action"]["event"]["context"] == {"customer_name": {"@path": "/form/customer_name"}}


def test_text_and_select_fields_can_share_a_form():
    _, by_id, _ = parts(build_form("t", [PICK, Field(name="note", label="Note")]))
    assert by_id["field_customer_name"]["component"] == "Select" and by_id["field_note"]["component"] == "TextField"


def test_a_form_with_a_select_passes_our_own_form_check():
    assert form_problems([A2uiEvent(build_form("t", [PICK]))]) == []


@pytest.mark.parametrize(
    "options",
    [[], ["a", "a"], ["a", ""], ["a", "   "], [f"o{i}" for i in range(51)]],
)
def test_options_that_cannot_be_chosen_from_are_refused(options):
    with pytest.raises(ValidationError):
        Field(name="x", label="X", options=options)


# --- a Skip button, so the user can walk away from the question --------------------------------

def test_a_form_can_have_a_skip_button_that_sends_the_cancel_event_with_nothing():
    _, by_id, _ = parts(build_form("t", [NAME], cancel_label="Skip"))
    assert by_id["cancel_label"]["text"] == "Skip"
    cancel = by_id["cancel"]
    assert cancel["component"] == "Button" and cancel["child"] == "cancel_label"
    assert cancel["action"] == {"event": {"name": CANCEL_EVENT}}
    assert "@checks" not in cancel  # it must work with the fields empty
    assert by_id["root_child"]["children"][-1] == "cancel"


def test_no_skip_button_unless_asked_for():
    _, by_id, _ = parts(build_form("t", [NAME]))
    assert "cancel" not in by_id and "cancel_label" not in by_id


def test_the_skip_button_fits_every_kind_of_form_and_the_sdk_accepts_it():
    other = Field(name="customer_name", label="Customer", options=["Sajan", "kunjumon"])
    for message in (
        build_form("t", [NAME], cancel_label="Skip"),
        build_form("t", [PICK], {"customer_name": "dropdown"}, cancel_label="Skip"),
        build_form("t", [PICK], {"customer_name": "buttons"}, cancel_label="Skip"),
        build_form("t", [other], {"customer_name": "chips"}, other=True, cancel_label="Skip"),
    ):
        _, by_id, _ = parts(message)
        assert "cancel" in by_id and form_problems([A2uiEvent(message)]) == []
        RendererState([CATALOG, ASK_CATALOG]).apply([message])
