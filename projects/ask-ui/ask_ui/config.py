"""Choose which agent ask-ui talks to, from environment variables."""

from collections.abc import Mapping

from ask_ui.ag_ui_proxy import AgUiProxy
from ask_ui.demo import DemoTurnRunner
from ask_ui.port import TurnRunner
from ask_ui.remote import RemoteTurnRunner


def runner_from_env(env: Mapping[str, str]) -> TurnRunner:
    """`AGENT_URL` set: use that agent server. Not set: use the built-in demo agent."""
    url = env.get("AGENT_URL", "").strip()
    return RemoteTurnRunner(url) if url else DemoTurnRunner()


def ag_ui_proxy_from_env(env: Mapping[str, str]) -> AgUiProxy | None:
    """`AGENT_URL` set: a pass-through to that agent server's AG-UI route. Not set: none, because the demo agent
    does not speak AG-UI."""
    url = env.get("AGENT_URL", "").strip()
    return AgUiProxy(url) if url else None
