import pytest
from a2ui.utils import RendererState
from pydantic import ValidationError

from ask_agent.ask_form import ANSWER_EVENT, Field, build_form
from ask_agent.forms import form_problems
from ask_agent.port import A2uiEvent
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
