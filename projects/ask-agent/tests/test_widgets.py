"""Which widget draws a choice, decided in code from the data, the page and a config file."""

import pytest
from pydantic import ValidationError

from ask_agent.widgets import (
    DEFAULT_FILE,
    WidgetConfig,
    choose_widget,
    effective,
    load_widget_config,
    other_enabled,
)

FEW = ["Sajan", "kunjumon"]
MANY = ["a", "b", "c", "d", "e"]


def test_the_shipped_config_file_loads_with_the_documented_defaults():
    config = load_widget_config(DEFAULT_FILE)
    assert config.allow == "all"
    assert config.buttons_max_options == 3
    assert config.buttons_max_label_chars == 24
    assert config.allow_other is True
    assert config.allow_style_hint is False  # off: the model over-used it when it was on


def test_a_config_file_can_limit_the_widgets_and_change_the_thresholds(tmp_path):
    file = tmp_path / "w.toml"
    file.write_text('allow = ["text", "dropdown"]\nbuttons_max_options = 2\nallow_other = false\n')
    config = load_widget_config(file)
    assert config.allow == ["text", "dropdown"] and config.buttons_max_options == 2 and not config.allow_other


def test_a_wrong_config_is_refused_in_words(tmp_path):
    for text in ('allow = ["text", "carousel"]', "buttons_max_options = 0", 'allow = "some"', "typo_key = 1"):
        file = tmp_path / "bad.toml"
        file.write_text(text)
        with pytest.raises((ValidationError, ValueError)):
            load_widget_config(file)


def test_the_file_is_found_from_the_environment_or_the_default(monkeypatch, tmp_path):
    file = tmp_path / "env.toml"
    file.write_text("buttons_max_options = 5\n")
    monkeypatch.setenv("ASK_WIDGETS_FILE", str(file))
    assert load_widget_config().buttons_max_options == 5
    monkeypatch.delenv("ASK_WIDGETS_FILE")
    assert load_widget_config().buttons_max_options == 3
    monkeypatch.setenv("ASK_WIDGETS_FILE", str(tmp_path / "missing.toml"))
    with pytest.raises(FileNotFoundError):
        load_widget_config()


def test_what_may_be_used_is_what_the_page_can_draw_and_the_config_allows():
    every = WidgetConfig()
    assert effective("all", every) == {"text", "dropdown", "buttons", "chips", "chart", "table", "stats"}
    assert effective("basic", every) == {"text", "buttons", "chips"}
    assert effective("none", every) == set()
    limited = WidgetConfig(allow=["text", "buttons", "chart"])
    assert effective("all", limited) == {"text", "buttons", "chart"}
    assert effective("basic", limited) == {"text", "buttons"}


def test_a_few_short_options_in_a_one_field_form_become_buttons():
    eff, config = effective("all", WidgetConfig()), WidgetConfig()
    assert choose_widget(FEW, 1, eff, config) == "buttons"
    assert choose_widget(["Sajan", "kunjumon", "third"], 1, eff, config) == "buttons"  # up to 3


def test_more_options_or_long_labels_or_a_bigger_form_become_a_dropdown():
    eff, config = effective("all", WidgetConfig()), WidgetConfig()
    assert choose_widget(MANY, 1, eff, config) == "dropdown"
    assert choose_widget(["x" * 25, "short"], 1, eff, config) == "dropdown"
    assert choose_widget(FEW, 2, eff, config) == "dropdown"  # a button would submit before the other field is filled


def test_a_page_with_only_basic_widgets_falls_back_to_chips_then_text():
    config = WidgetConfig()
    basic = effective("basic", config)
    assert choose_widget(FEW, 1, basic, config) == "buttons"
    assert choose_widget(MANY, 1, basic, config) == "chips"
    assert choose_widget(FEW, 2, basic, config) == "chips"
    assert choose_widget(MANY, 1, {"text"}, config) == "text"
    assert choose_widget(FEW, 1, set(), config) == "text"


def test_no_options_is_always_a_text_box():
    assert choose_widget(None, 1, effective("all", WidgetConfig()), WidgetConfig()) == "text"


def test_the_thresholds_come_from_the_config():
    config = WidgetConfig(buttons_max_options=5, buttons_max_label_chars=3)
    eff = effective("all", config)
    assert choose_widget(MANY, 1, eff, config) == "buttons"
    assert choose_widget(FEW, 1, eff, config) == "dropdown"  # the labels are longer than 3 characters


def test_an_other_box_is_for_one_field_choice_forms_when_the_config_allows_it():
    on, off = WidgetConfig(), WidgetConfig(allow_other=False)
    for kind in ("buttons", "chips", "dropdown"):
        assert other_enabled(kind, 1, on) is True
        assert other_enabled(kind, 1, off) is False
        assert other_enabled(kind, 2, on) is False  # two fields share one submit button
    assert other_enabled("text", 1, on) is False


def test_a_style_hint_from_the_model_is_used_when_it_fits_and_the_page_can_draw_it():
    config = WidgetConfig()
    everything = effective("all", config)
    assert choose_widget(MANY, 1, everything, config, hint="chips") == "chips"  # automatic would be a dropdown
    assert choose_widget(FEW, 1, everything, config, hint="dropdown") == "dropdown"  # automatic would be buttons
    assert choose_widget(FEW, 1, everything, config, hint="buttons") == "buttons"


def test_a_style_hint_that_cannot_work_is_ignored_and_the_automatic_rule_decides():
    config = WidgetConfig()
    everything, basic = effective("all", config), effective("basic", config)
    assert choose_widget(MANY, 1, everything, config, hint="buttons") == "dropdown"  # too many options
    assert choose_widget(["x" * 25, "y"], 1, everything, config, hint="buttons") == "dropdown"  # labels too long
    assert choose_widget(FEW, 2, everything, config, hint="buttons") == "dropdown"  # two fields share a button
    assert choose_widget(MANY, 1, basic, config, hint="dropdown") == "chips"  # the page cannot draw a dropdown
    limited = WidgetConfig(allow=["text", "dropdown"])
    assert choose_widget(FEW, 1, effective("all", limited), limited, hint="chips") == "dropdown"  # config forbids chips
    assert choose_widget(None, 1, everything, config, hint="chips") == "text"  # nothing to choose from


def test_the_skip_button_is_on_by_default_and_the_config_can_turn_it_off(tmp_path):
    assert WidgetConfig().allow_cancel is True
    assert load_widget_config(DEFAULT_FILE).allow_cancel is True
    file = tmp_path / "w.toml"
    file.write_text("allow_cancel = false\n")
    assert load_widget_config(file).allow_cancel is False
