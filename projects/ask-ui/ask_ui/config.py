"""Choose which agent server ask-ui talks to, from environment variables."""

from collections.abc import Mapping

from ask_ui.ag_ui_proxy import AgUiProxy

DEFAULT_AGENT_URL = "http://localhost:9000"  # where ask-agent runs by default


def ag_ui_proxy_from_env(env: Mapping[str, str]) -> AgUiProxy:
    """A pass-through to the AG-UI route of the agent server at `AGENT_URL` (default: where ask-agent normally runs).
    If nothing is listening there the page gets a 502 with a fixed sentence, not a crash."""
    url = env.get("AGENT_URL", "").strip() or DEFAULT_AGENT_URL
    return AgUiProxy(url)
