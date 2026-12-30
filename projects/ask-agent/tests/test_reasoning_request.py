"""A bundle can ask the model for a reasoning summary, and only then is it asked."""

import pytest

from ask_agent import san_agent
from ask_agent.bundle.loader import load_bundle
from ask_agent.bundle.profile import BundleError, ReasoningSpec, read_profile
from ask_agent.llm import build_model
from tests.support import FakeChat

BASE = 'name = "Acme Bot"\nmodel = "azure/responses/x"\nfeatures = []\n'


def folder_with(tmp_path, extra):
    (tmp_path / "profile.toml").write_text(BASE + extra)
    return tmp_path


def test_a_profile_without_a_reasoning_table_asks_for_nothing(tmp_path):
    assert read_profile(folder_with(tmp_path, "")).reasoning is None


def test_the_reasoning_table_reads_with_its_defaults(tmp_path):
    profile = read_profile(folder_with(tmp_path, "[reasoning]\n"))
    assert profile.reasoning == ReasoningSpec(effort="medium", summary="detailed")


def test_the_reasoning_table_reads_what_is_written(tmp_path):
    profile = read_profile(folder_with(tmp_path, '[reasoning]\neffort = "high"\nsummary = "concise"\n'))
    assert profile.reasoning == ReasoningSpec(effort="high", summary="concise")


@pytest.mark.parametrize("extra", ['effort = "extreme"', 'summary = "full"', "depth = 3"])
def test_a_bad_reasoning_table_names_the_file_and_field(tmp_path, extra):
    with pytest.raises(BundleError) as problem:
        read_profile(folder_with(tmp_path, f"[reasoning]\n{extra}\n"))
    assert "profile.toml" in str(problem.value) and "reasoning" in str(problem.value)


def test_a_model_without_reasoning_is_built_as_before():
    assert build_model("azure/x").model_kwargs == {}
    assert build_model("azure/x", None).model_kwargs == {}


def test_a_reasoning_summary_is_requested_with_the_dict_form():
    # The string form of reasoning_effort returns no reasoning text: only the dict with a summary does.
    model = build_model("azure/responses/x", ReasoningSpec(effort="low", summary="auto"))
    assert model.model_kwargs == {"reasoning_effort": {"effort": "low", "summary": "auto"}}


def test_summary_off_sets_the_effort_but_does_not_ask_for_text():
    model = build_model("azure/responses/x", ReasoningSpec(effort="high", summary="off"))
    assert model.model_kwargs == {"reasoning_effort": "high"}


def test_the_agent_gets_the_bundles_reasoning_settings(tmp_path, monkeypatch):
    seen = []

    def record(name, reasoning=None):
        seen.append((name, reasoning))
        return FakeChat(messages=iter([]))

    monkeypatch.setattr(san_agent, "build_model", record)
    bundle = load_bundle(folder_with(tmp_path, '[reasoning]\neffort = "low"\n'))
    san_agent.build_default_agent(bundle)
    assert seen == [("azure/responses/x", ReasoningSpec(effort="low", summary="detailed"))]
