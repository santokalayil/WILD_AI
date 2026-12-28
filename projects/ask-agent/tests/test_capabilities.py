import pytest
from pydantic import ValidationError

from ask_agent.capabilities import catalog_names, supported_catalog_ids
from ask_agent.catalog import ASK_CATALOG_ID
from ask_agent.reply import CATALOG


def caps(*ids):
    return {"1.0": {"supportedCatalogIds": list(ids)}}


def test_nothing_sent_is_none_so_the_agent_can_tell_it_apart_from_an_empty_list():
    assert supported_catalog_ids(None) is None


def test_the_ids_come_back_in_the_clients_order_of_preference():
    assert supported_catalog_ids(caps(ASK_CATALOG_ID, CATALOG.catalog_id)) == [ASK_CATALOG_ID, CATALOG.catalog_id]


def test_capabilities_without_a_1_0_entry_mean_no_catalogs():
    assert supported_catalog_ids({}) == []


@pytest.mark.parametrize("bad", [{"1.0": {}}, {"1.0": {"supportedCatalogIds": "x"}}, {"v9": {"supportedCatalogIds": []}}])
def test_a_wrong_shape_is_rejected(bad):
    with pytest.raises(ValidationError):
        supported_catalog_ids(bad)


def test_known_ids_get_short_names_and_unknown_ones_keep_their_id():
    assert catalog_names([CATALOG.catalog_id, ASK_CATALOG_ID, "https://other.example/x.json"]) == [
        "basic",
        "ask",
        "https://other.example/x.json",
    ]
