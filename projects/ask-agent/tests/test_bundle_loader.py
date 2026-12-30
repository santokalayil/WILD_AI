import asyncio
from pathlib import Path

import pytest

from ask_agent.bundle import loader
from ask_agent.bundle.loader import Bundle, BundleError, bundle_folder, load_bundle

HEAD = 'name = "Acme Bot"\nmodel = "azure/x"\n'
GREET = '''
from langchain.tools import tool
from ask_agent.progress import labeled


@labeled("Greeting")
@tool
def greet(name: str) -> str:
    """Say hello."""
    return f"hello {name}"


TOOLS = [greet]
'''


def make(folder: Path, profile: str, tools_py: str | None = None, files: dict[str, str] | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "profile.toml").write_text(HEAD + profile)
    if tools_py is not None:
        (folder / "tools.py").write_text(tools_py)
    for name, text in (files or {}).items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    return folder


def names(bundle: Bundle) -> list[str]:
    return [tool.name for tool in bundle.tools]


def test_the_folder_comes_from_the_argument_then_the_env_then_demo(tmp_path, monkeypatch):
    demo, from_env, from_arg = (make(tmp_path / n, "features = []\n") for n in ("demo", "env", "arg"))
    monkeypatch.setattr(loader, "DEMO_FOLDER", demo)
    monkeypatch.delenv("ASK_CLIENT_DIR", raising=False)
    assert bundle_folder() == demo
    monkeypatch.setenv("ASK_CLIENT_DIR", str(from_env))
    assert bundle_folder() == from_env
    assert bundle_folder(from_arg) == from_arg


def test_a_path_with_a_tilde_and_spaces_loads(tmp_path, monkeypatch):
    home = tmp_path / "my home"
    make(home / "my bundle", "features = []\n")
    monkeypatch.setenv("HOME", str(home))
    assert load_bundle("~/my bundle").name == "Acme Bot"


def test_a_missing_folder_is_a_clear_error(tmp_path):
    with pytest.raises(BundleError) as error:
        load_bundle(tmp_path / "nowhere")
    assert str(tmp_path / "nowhere") in str(error.value)


def test_a_folder_without_a_profile_is_a_clear_error(tmp_path):
    with pytest.raises(BundleError) as error:
        load_bundle(tmp_path)
    assert str(tmp_path) in str(error.value)


def test_features_off_leave_their_tools_out(tmp_path):
    bundle = load_bundle(make(tmp_path, 'features = ["charts"]\n', GREET))
    assert names(bundle) == ["show_chart", "greet"]
    assert not {"get_sales", "get_customer_details", "list_customers"} & set(names(bundle))  # no demo tool leaks in


def test_bundle_tools_load_from_tools_py_and_get_labels(tmp_path):
    bundle = load_bundle(make(tmp_path, "features = []\n", GREET))
    assert names(bundle) == ["greet"]
    assert bundle.labels["greet"].text == "Greeting"


def test_a_tools_py_that_raises_names_the_file(tmp_path):
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path, "features = []\n", 'raise RuntimeError("boom")\n'))
    assert "tools.py" in str(error.value) and "boom" in str(error.value)


def test_a_tools_py_without_a_TOOLS_list_names_the_file(tmp_path):
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path, "features = []\n", "x = 1\n"))
    assert "tools.py" in str(error.value) and "TOOLS" in str(error.value)


def test_a_tool_name_clash_is_an_error(tmp_path):
    clash = GREET.replace("def greet", "def show_chart").replace("[greet]", "[show_chart]")
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path / "a", 'features = ["charts"]\n', clash))
    assert "show_chart" in str(error.value)
    twice = GREET.replace("TOOLS = [greet]", "TOOLS = [greet, greet]")
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path / "b", "features = []\n", twice))
    assert "greet" in str(error.value)


SUB = '[[subagents]]\nkind = "local"\nname = "analyst"\ndescription = "Looks at numbers."\nprompt = "subagents/analyst.md"\n'


def test_a_local_subagent_gets_its_prompt_and_tools(tmp_path):
    profile = "features = []\n" + SUB + 'tools = ["greet"]\n'
    bundle = load_bundle(make(tmp_path, profile, GREET, {"subagents/analyst.md": "You analyse."}))
    sub = bundle.subagents[0]
    assert (sub["name"], sub["description"], sub["system_prompt"]) == ("analyst", "Looks at numbers.", "You analyse.")
    assert [t.name for t in sub["tools"]] == ["greet"]


def test_a_subagent_naming_an_unknown_tool_is_an_error(tmp_path):
    profile = "features = []\n" + SUB + 'tools = ["nope"]\n'
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path, profile, GREET, {"subagents/analyst.md": "x"}))
    assert "analyst" in str(error.value) and "nope" in str(error.value)


def test_a_missing_subagent_prompt_file_is_an_error(tmp_path):
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path, "features = []\n" + SUB))
    assert "analyst.md" in str(error.value)


def test_an_agent_protocol_subagent_says_not_built_yet(tmp_path):
    profile = 'features = []\n[[subagents]]\nkind = "agent-protocol"\nname = "r"\ndescription = "d"\n'
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path, profile))
    assert "not built yet" in str(error.value) and "r" in str(error.value)


def test_prompt_parts_carry_persona_client_text_and_widgets(tmp_path):
    plain = load_bundle(make(tmp_path / "a", 'features = ["ask_user"]\n', None, {"prompt.md": "ACME RULE\n"}))
    parts = plain.prompt_parts
    assert parts.persona.startswith("You are Acme Bot, a helpful assistant.")
    assert parts.client_text == "ACME RULE\n"
    assert "text" in parts.widgets and "chart" not in parts.widgets
    assert parts.keeps_subagent_tool is False
    with_sub = load_bundle(make(tmp_path / "b", "features = []\n" + SUB, None, {"subagents/analyst.md": "x"}))
    assert with_sub.prompt_parts.keeps_subagent_tool is True
    assert with_sub.prompt_parts.client_text == ""  # no prompt.md is fine


def test_load_bundle_works_inside_a_running_loop(tmp_path):
    # uvicorn imports the app inside its running loop, and the server loads the bundle on import
    folder = make(tmp_path, "features = []\n")

    async def inside():
        return load_bundle(folder)

    assert asyncio.run(inside()).name == "Acme Bot"


def test_mcp_servers_and_a2a_agents_are_not_built_yet(tmp_path):
    # replaced by the real thing in the MCP and A2A tasks
    mcp = 'features = []\n[[mcp_servers]]\nname = "m"\nurl = "http://x"\ntools = ["t"]\n'
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path / "a", mcp))
    assert "not built yet" in str(error.value) and "mcp_servers" in str(error.value)
    a2a = 'features = []\n[[subagents]]\nkind = "a2a"\nname = "r"\ndescription = "d"\nurl = "http://x"\n'
    with pytest.raises(BundleError) as error:
        load_bundle(make(tmp_path / "b", a2a))
    assert "not built yet" in str(error.value) and "r" in str(error.value)


@pytest.mark.parametrize("module", ["ask_agent.features", "ask_agent.bundle.profile", "ask_agent.bundle.loader"])
def test_each_module_imports_first_in_a_fresh_interpreter(module):
    # an import circle shows only for some orders, and pytest imports in one order
    import subprocess
    import sys

    done = subprocess.run([sys.executable, "-c", f"import {module}"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-400:]
