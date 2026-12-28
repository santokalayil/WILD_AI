import json

from ask_agent.turnlog import describe_a2ui, describe_request

CLICK = {
    "version": "1.0",
    "action": {
        "name": "provide_customer_name",
        "surfaceId": "form-2",
        "sourceComponentId": "b",
        "timestamp": "2026-12-25T03:01:45.074Z",
        "context": {"customer_name": ""},
    },
}

CREATE = {
    "version": "1.0",
    "createSurface": {
        "surfaceId": "form-2",
        "components": [
            {"id": "f", "component": "TextField", "value": {"@path": "/form/customer"}},
            {
                "id": "b",
                "component": "Button",
                "action": {"event": {"name": "go", "context": {"customer_name": {"@path": "/form/name"}}}},
            },
        ],
    },
}


def test_a_click_is_described_with_its_name_surface_and_context():
    text = describe_request(json.dumps(CLICK))
    assert "action provide_customer_name" in text
    assert "surface=form-2" in text
    assert "'customer_name': ''" in text


def test_typed_text_is_described_by_length_only():
    text = describe_request("what is my name")
    assert text == "text (15 chars)"


def test_a_created_surface_shows_its_id_the_field_path_and_the_button_binding():
    text = describe_a2ui(CREATE)
    assert "createSurface surface=form-2" in text
    assert "TextField value=/form/customer" in text
    assert "Button event=go" in text
    assert "customer_name': '/form/name'" in text
    assert "checks=False" in text


def test_a_button_with_a_check_says_so():
    message = json.loads(json.dumps(CREATE))
    message["createSurface"]["components"][1]["@checks"] = [{"condition": {}}]
    assert "checks=True" in describe_a2ui(message)


def test_other_messages_just_show_kind_and_surface():
    assert describe_a2ui({"version": "1.0", "deleteSurface": {"surfaceId": "x"}}) == "deleteSurface surface=x"


def test_the_catalogs_line_says_what_the_client_supports_or_that_nothing_was_sent():
    from ask_agent.turnlog import describe_catalogs

    assert describe_catalogs(None) == "catalogs=not sent"
    assert describe_catalogs([]) == "catalogs=none"
    assert describe_catalogs(["basic", "ask"]) == "catalogs=basic,ask"
