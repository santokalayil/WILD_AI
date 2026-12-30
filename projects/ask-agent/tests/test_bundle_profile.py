from pathlib import Path

import pytest

from ask_agent.bundle.profile import BundleError, read_profile

FULL = """
name = "Acme Bot"
model = "azure/gpt-6-luna"
features = ["ask_user", "charts"]

[widgets]
allow_cancel = true

[[mcp_servers]]
name = "tools"
url = "http://127.0.0.1:8101/mcp"
tools = ["shout"]

[[subagents]]
kind = "a2a"
name = "shouter"
description = "Repeats a message in capitals."
url = "http://127.0.0.1:8102"
"""

BASE = 'name = "Acme Bot"\nmodel = "azure/x"\nfeatures = []\n'


def bundle(tmp_path: Path, text: str) -> Path:
    (tmp_path / "profile.toml").write_text(text)
    return tmp_path


def test_a_full_profile_reads(tmp_path):
    profile = read_profile(bundle(tmp_path, FULL))
    assert profile.name == "Acme Bot"
    assert profile.model == "azure/gpt-6-luna"
    assert profile.features == ["ask_user", "charts"]
    assert profile.subagents[0].kind == "a2a"
    assert profile.mcp_servers[0].tools == ["shout"]
    assert profile.widgets.allow_cancel is True


def test_an_unknown_key_is_refused(tmp_path):
    with pytest.raises(BundleError) as error:
        read_profile(bundle(tmp_path, BASE + 'colour = "red"\n'))
    assert "profile.toml" in str(error.value) and "colour" in str(error.value)


def test_a_missing_profile_names_the_folder(tmp_path):
    with pytest.raises(BundleError) as error:
        read_profile(tmp_path)
    assert str(tmp_path) in str(error.value)


def test_an_mcp_server_needs_an_allow_list(tmp_path):
    text = BASE + '[[mcp_servers]]\nname = "t"\nurl = "http://x"\ntools = []\n'
    with pytest.raises(BundleError) as error:
        read_profile(bundle(tmp_path, text))
    assert "tools" in str(error.value)


def test_two_entries_with_one_name_are_refused(tmp_path):
    one = '[[subagents]]\nkind = "local"\nname = "x"\ndescription = "d"\nprompt = "p.md"\n'
    with pytest.raises(BundleError) as error:
        read_profile(bundle(tmp_path, BASE + one + one))
    assert "x" in str(error.value)
    server = '[[mcp_servers]]\nname = "x"\nurl = "http://x"\ntools = ["a"]\n'
    with pytest.raises(BundleError) as error:
        read_profile(bundle(tmp_path, BASE + server + server))
    assert "x" in str(error.value)


def test_a_bad_widgets_key_is_refused(tmp_path):
    with pytest.raises(BundleError) as error:
        read_profile(bundle(tmp_path, BASE + "[widgets]\nallow_cancle = true\n"))
    assert "allow_cancle" in str(error.value)


def test_the_readme_example_is_a_valid_profile():
    import re
    import tomllib
    from pathlib import Path

    from ask_agent.bundle.profile import BundleProfile

    readme = (Path(__file__).parent.parent / "README.md").read_text()
    section = readme.split("## Client bundles", 1)[1]
    example = re.search(r"```toml\n(.*?)```", section, re.S).group(1)
    profile = BundleProfile.model_validate(tomllib.loads(example))  # the docs must not drift from the reader
    assert [s.name for s in profile.mcp_servers] == ["orders"] and [s.name for s in profile.subagents] == ["refunds"]
