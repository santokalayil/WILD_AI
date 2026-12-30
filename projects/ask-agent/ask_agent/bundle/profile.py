"""The shape of a bundle's `profile.toml`, and the reader that checks it.

Every problem is a `BundleError` that names the file and the field, so a client's folder fails at start with a
message the owner can act on, not in the middle of a chat. Secrets never go in the file: `headers_env` names the
environment variable that holds each header's value.
"""

import tomllib
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from ask_agent.widgets import WidgetConfig

PROFILE = "profile.toml"


class BundleError(Exception):
    """A bundle that cannot be loaded. The message names the file and what is wrong."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class McpServerSpec(_Strict):
    name: str
    url: str
    tools: list[str] = Field(min_length=1)  # an allow-list: no "all tools"
    headers_env: dict[str, str] = Field(default_factory=dict)  # header name -> name of the environment variable
    optional: bool = False  # unreachable at start: skip with a warning instead of stopping
    timeout_seconds: float = Field(default=30.0, gt=0)


class LocalSubAgentSpec(_Strict):
    kind: Literal["local"]
    name: str
    description: str
    prompt: str  # a file, relative to the bundle folder
    tools: list[str] = Field(default_factory=list)
    model: str | None = None


class A2aSubAgentSpec(_Strict):
    kind: Literal["a2a"]
    name: str
    description: str
    url: str
    headers_env: dict[str, str] = Field(default_factory=dict)
    optional: bool = False
    timeout_seconds: float = Field(default=30.0, gt=0)


class AgentProtocolSubAgentSpec(_Strict):
    """Reserved: the file format accepts it, the loader says it is not built yet."""

    kind: Literal["agent-protocol"]
    name: str
    description: str


SubAgentSpec = Annotated[LocalSubAgentSpec | A2aSubAgentSpec | AgentProtocolSubAgentSpec, Field(discriminator="kind")]


class ReasoningSpec(_Strict):
    """Ask the model to show a summary of its reasoning. Leave the table out and nothing is asked.

    It only works on a model route that returns summaries (for Azure through LiteLLM, `azure/responses/<deployment>`).
    The summary is written by the provider; it is not the model's raw chain of thought."""

    effort: Literal["low", "medium", "high"] = "medium"
    summary: Literal["auto", "concise", "detailed", "off"] = "detailed"  # off: set the effort, ask for no text


class BundleProfile(_Strict):
    name: str  # the persona's name
    model: str
    reasoning: ReasoningSpec | None = None
    features: list[str]
    widgets: WidgetConfig = Field(default_factory=WidgetConfig)
    mcp_servers: list[McpServerSpec] = Field(default_factory=list)
    subagents: list[SubAgentSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def _names_are_unique(self):
        for label, entries in (("mcp_servers", self.mcp_servers), ("subagents", self.subagents)):
            names = [entry.name for entry in entries]
            for name in names:
                if names.count(name) > 1:
                    raise ValueError(f"two {label} are named {name!r}")
        return self


def read_profile(folder: Path) -> BundleProfile:
    path = Path(folder) / PROFILE
    try:
        raw = tomllib.loads(path.read_text())
    except FileNotFoundError:
        raise BundleError(f"{path}: no {PROFILE} in this folder") from None
    except tomllib.TOMLDecodeError as problem:
        raise BundleError(f"{path}: not valid TOML: {problem}") from None
    try:
        return BundleProfile.model_validate(raw)
    except ValidationError as problem:
        first = problem.errors()[0]
        where = ".".join(str(part) for part in first["loc"]) or "(whole file)"
        raise BundleError(f"{path}: {where}: {first['msg']}") from None
