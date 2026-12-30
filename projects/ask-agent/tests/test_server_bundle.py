"""How the server picks its bundle. `create_agent(env)` is the start-up wiring behind `ask_agent/server.py`,
split out so it can be called with a made-up environment."""

import pytest

from ask_agent import san_agent
from ask_agent.bundle.loader import load_bundle
from ask_agent.demo import DemoAgent
from ask_agent.san_agent import SanAgent, build_default_agent
from ask_agent.startup import create_agent
from support import FakeChat


def make_bundle(folder, profile):
    folder.mkdir(parents=True)
    (folder / "profile.toml").write_text('name = "Acme Bot"\n' + profile)
    return folder


def test_build_default_agent_uses_the_profile_model(tmp_path, monkeypatch):
    asked = []

    def record(name, reasoning=None):
        asked.append(name)
        return FakeChat(messages=iter([]))

    monkeypatch.setattr(san_agent, "build_model", record)
    bundle = load_bundle(make_bundle(tmp_path / "acme", 'model = "azure/other"\nfeatures = []\n'))
    build_default_agent(bundle)
    assert asked == ["azure/other"]


def test_a_bad_bundle_stops_the_start_with_its_message(tmp_path, capsys):
    empty = tmp_path / "no-profile"
    empty.mkdir()
    with pytest.raises(SystemExit) as stop:
        create_agent({"ASK_CLIENT_DIR": str(empty)})
    assert stop.value.code != 0
    assert str(empty) in capsys.readouterr().err  # the owner sees which folder is wrong


def test_a_missing_folder_stops_the_start_too(tmp_path, capsys):
    with pytest.raises(SystemExit):
        create_agent({"ASK_CLIENT_DIR": str(tmp_path / "nowhere")})
    assert "nowhere" in capsys.readouterr().err


def test_the_demo_switch_needs_no_bundle_and_no_model():
    assert isinstance(create_agent({"ASK_AGENT_DEMO": "1", "ASK_CLIENT_DIR": "/does/not/exist"}), DemoAgent)


def test_the_user_name_and_id_come_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setattr(san_agent, "build_model", lambda name, reasoning=None: FakeChat(messages=iter([])))
    folder = make_bundle(tmp_path / "acme", 'model = "azure/other"\nfeatures = []\n')
    agent = create_agent({"ASK_CLIENT_DIR": str(folder), "ASK_USER_NAME": "Ada", "ASK_USER_ID": "u-7"})
    assert isinstance(agent, SanAgent)
    assert (agent.user_name, agent.user_id) == ("Ada", "u-7")
