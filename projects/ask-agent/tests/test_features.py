import pytest

from ask_agent.bundle.profile import BundleError
from ask_agent.features import FEATURES, features_named
from ask_agent.progress import labels_of


def test_the_registry_lists_the_four_features():
    assert set(FEATURES) == {"ask_user", "charts", "tables", "stats"}


def test_an_unknown_feature_lists_the_valid_ones():
    with pytest.raises(BundleError) as error:
        features_named(["ask_user", "nope"])
    text = str(error.value)
    assert "nope" in text and "ask_user" in text and "charts" in text


def test_each_tool_belongs_to_one_feature():
    names = [tool.name for feature in FEATURES.values() for tool in feature.tools]
    assert sorted(names) == sorted({"ask_user", "show_chart", "show_table", "show_stats"})


def test_every_feature_tool_has_a_status_label():
    tools = [tool for feature in FEATURES.values() for tool in feature.tools]
    assert set(labels_of(tools)) == {tool.name for tool in tools}


def test_features_come_back_in_the_order_asked():
    assert [f.name for f in features_named(["stats", "ask_user"])] == ["stats", "ask_user"]


def test_each_feature_names_the_widgets_it_needs():
    assert FEATURES["ask_user"].widgets == {"text", "dropdown", "buttons", "chips"}
    assert FEATURES["charts"].widgets == {"chart"}
    assert FEATURES["tables"].widgets == {"table"}
    assert FEATURES["stats"].widgets == {"stats"}
