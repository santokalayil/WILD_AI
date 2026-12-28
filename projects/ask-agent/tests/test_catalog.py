import json

import pytest
from a2ui.core import A2uiError
from a2ui.utils import RendererState

from ask_agent.catalog import ASK_CATALOG, ASK_CATALOG_ID, custom, surface_message
from ask_agent.reply import CATALOG


def test_the_agent_holds_the_page_catalog_as_a_file_with_only_the_four_components():
    assert ASK_CATALOG.catalog_id == ASK_CATALOG_ID == "https://ask.local/catalogs/ask/v1.json"
    assert set(ASK_CATALOG.to_json()["components"]) == {"Chart", "Select", "Stat", "Table"}


def test_custom_tags_a_component_with_the_catalog_it_comes_from():
    assert custom({"id": "x", "component": "Stat"}) == {"id": "x", "component": "Stat", "@catalogId": ASK_CATALOG_ID}


def test_a_surface_names_the_basic_catalog_as_its_default():
    message = surface_message("t", [{"id": "root", "component": "Text", "text": "hi"}])
    assert message["createSurface"]["catalogId"] == CATALOG.catalog_id


def test_a_mixed_surface_is_accepted_and_a_wrong_value_in_our_component_is_rejected():
    components = [
        {"id": "root", "component": "Card", "child": "stat_1"},
        custom({"id": "stat_1", "component": "Stat", "label": "Total", "value": 850}),
    ]
    RendererState([CATALOG, ASK_CATALOG]).apply([surface_message("t", components)])
    components[1]["label"] = 5
    with pytest.raises(A2uiError):
        RendererState([CATALOG, ASK_CATALOG]).apply([surface_message("t", components)])


def test_the_catalog_file_is_plain_json_with_the_page_id():
    from pathlib import Path

    text = (Path(__file__).parents[1] / "ask_agent" / "ask_catalog.json").read_text(encoding="utf-8")
    assert json.loads(text)["catalogId"] == ASK_CATALOG_ID
