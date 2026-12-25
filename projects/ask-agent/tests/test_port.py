import json

from ask_agent.port import parse_action

ACTION = {
    "version": "1.0",
    "action": {
        "name": "provide_customer_name",
        "surfaceId": "s",
        "sourceComponentId": "b",
        "timestamp": "2026-12-25T03:01:45.074Z",
        "context": {"customer_name": "santo"},
    },
}


def test_parse_action_returns_the_action_payload():
    assert parse_action(json.dumps(ACTION))["name"] == "provide_customer_name"


def test_parse_action_ignores_plain_text_and_other_json():
    assert parse_action("just text") is None
    assert parse_action('{"no": "action"}') is None
