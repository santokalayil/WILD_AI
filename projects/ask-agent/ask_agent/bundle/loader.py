"""Turn a bundle folder into the pieces the agent is built from.

One folder, read once at start: `profile.toml` (what is switched on), `prompt.md` (the client's wording),
`tools.py` (the client's own tools, a `TOOLS` list) and prompt files for local sub-agents. Every failure is a
`BundleError` that names the file, so a bad bundle stops the start with a message the owner can act on.
"""

import importlib.util
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.tools import BaseTool

from ask_agent.bundle.a2a_agent import build_a2a_subagents
from ask_agent.bundle.mcp_tools import load_mcp_tools
from ask_agent.bundle.parts import PromptParts
from ask_agent.bundle.profile import (
    A2aSubAgentSpec,
    AgentProtocolSubAgentSpec,
    BundleError,
    BundleProfile,
    LocalSubAgentSpec,
    read_profile,
)
from ask_agent.bundle.runsync import run_sync
from ask_agent.features import features_named
from ask_agent.llm import build_model
from ask_agent.progress import ToolLabel, labels_of
from ask_agent.widgets import WidgetConfig

DEMO_FOLDER = Path(__file__).with_name("demo")  # the only bundle that ships in this (public) repo
TOOLS_FILE = "tools.py"
PROMPT_FILE = "prompt.md"


@dataclass
class Bundle:
    name: str
    model: str
    profile: BundleProfile
    prompt_parts: PromptParts
    tools: list[BaseTool]  # everything the main agent may call: shared features, then the bundle's own
    subagents: list[dict[str, Any]]  # what `create_deep_agent(subagents=...)` takes
    widgets: WidgetConfig
    labels: dict[str, ToolLabel]


def bundle_folder(folder: Path | str | None = None) -> Path:
    """The argument, else ASK_CLIENT_DIR, else the demo. `~` is expanded. It must be a folder."""
    chosen = folder or os.environ.get("ASK_CLIENT_DIR") or DEMO_FOLDER
    path = Path(chosen).expanduser()
    if not path.is_dir():
        raise BundleError(f"{path}: this bundle folder does not exist")
    return path


def _bundle_tools(folder: Path) -> list[BaseTool]:
    path = folder / TOOLS_FILE
    if not path.exists():
        return []
    module_name = f"ask_bundle_tools_{abs(hash(str(path.resolve())))}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module  # tool schemas resolve their annotations through the module
    try:
        spec.loader.exec_module(module)
    except Exception as problem:
        sys.modules.pop(module_name, None)
        raise BundleError(f"{path}: could not be imported: {type(problem).__name__}: {problem}") from problem
    tools = getattr(module, "TOOLS", None)
    if not isinstance(tools, list):
        raise BundleError(f"{path}: it must define a list called TOOLS")
    for tool in tools:
        if not isinstance(tool, BaseTool):
            raise BundleError(f"{path}: TOOLS holds {tool!r}, which is not a LangChain tool")
    return tools


def _all_tools(folder: Path, profile: BundleProfile) -> tuple[list[BaseTool], frozenset[str]]:
    features = features_named(profile.features)
    shared = [tool for feature in features for tool in feature.tools]
    own = _bundle_tools(folder)
    seen: set[str] = set()
    for tool in [*shared, *own]:
        if tool.name in seen:
            raise BundleError(f"{folder / TOOLS_FILE}: a tool named {tool.name!r} is already provided")
        seen.add(tool.name)
    widgets = frozenset().union(*(feature.widgets for feature in features))
    return [*shared, *own], widgets


def _local_subagent(folder: Path, spec: LocalSubAgentSpec, tools: list[BaseTool]) -> dict[str, Any]:
    prompt_path = folder / spec.prompt
    try:
        prompt = prompt_path.read_text()
    except OSError:
        raise BundleError(f"{prompt_path}: the prompt file of sub-agent {spec.name!r} cannot be read") from None
    by_name = {tool.name: tool for tool in tools}
    missing = [name for name in spec.tools if name not in by_name]
    if missing:
        raise BundleError(f"{folder / 'profile.toml'}: sub-agent {spec.name!r} names a tool that does not exist: {missing[0]!r}")
    sub: dict[str, Any] = {
        "name": spec.name,
        "description": spec.description,
        "system_prompt": prompt,
        "tools": [by_name[name] for name in spec.tools],
    }
    if spec.model:
        sub["model"] = build_model(spec.model)
    return sub


async def aload_bundle(folder: Path | str | None = None) -> Bundle:
    folder = bundle_folder(folder)
    profile = read_profile(folder)
    tools, widgets = _all_tools(folder, profile)
    taken = {tool.name for tool in tools}
    for tool in await load_mcp_tools(profile.mcp_servers):
        if tool.name in taken:
            raise BundleError(f"{folder / 'profile.toml'}: the MCP tool {tool.name!r} has the same name as another tool")
        taken.add(tool.name)
        tools.append(tool)
    remote = {sub["name"]: sub for sub in await build_a2a_subagents([s for s in profile.subagents if isinstance(s, A2aSubAgentSpec)])}
    subagents: list[dict[str, Any]] = []
    for spec in profile.subagents:  # in the order the profile lists them
        if isinstance(spec, LocalSubAgentSpec):
            subagents.append(_local_subagent(folder, spec, tools))
        elif isinstance(spec, A2aSubAgentSpec):
            if spec.name in remote:  # an optional one that could not be reached is missing
                subagents.append(remote[spec.name])
        elif isinstance(spec, AgentProtocolSubAgentSpec):
            raise BundleError(f"{folder / 'profile.toml'}: sub-agent {spec.name!r} of kind {spec.kind!r} is not built yet")
    prompt_file = folder / PROMPT_FILE
    parts = PromptParts(
        persona=f"You are {profile.name}, a helpful assistant.\n\n",
        client_text=prompt_file.read_text() if prompt_file.exists() else "",
        widgets=widgets,
        keeps_subagent_tool=bool(subagents),
    )
    return Bundle(
        name=profile.name,
        model=profile.model,
        profile=profile,
        prompt_parts=parts,
        tools=tools,
        subagents=subagents,
        widgets=profile.widgets,
        labels=_labels(tools, subagents),
    )


def _labels(tools: list[BaseTool], subagents: list[dict[str, Any]]) -> dict[str, ToolLabel]:
    labels = labels_of(tools)
    if subagents:  # Deep Agents' own `task` tool hands work to a sub-agent; say which one instead of "Using task"
        labels.setdefault("task", ToolLabel("Asking a sub-agent", "subagent_type"))
    return labels


def load_bundle(folder: Path | str | None = None) -> Bundle:
    """`aload_bundle` for code that is not async. It also works inside a running loop (uvicorn imports the app
    there), by running the load on a worker thread with its own loop."""
    return run_sync(aload_bundle(folder))
