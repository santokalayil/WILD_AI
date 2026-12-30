"""Pick and build the agent the server runs.

Kept apart from `server.py` because importing `server` starts a real agent; this module can be imported
(and called with a made-up environment) in tests.
"""

import sys
from collections.abc import Mapping

from ask_agent.bundle.loader import load_bundle
from ask_agent.bundle.profile import BundleError
from ask_agent.demo import DemoAgent
from ask_agent.port import Agent
from ask_agent.san_agent import SanAgent, build_default_agent

# Hard-coded until the name and the id come from the sign-in token.
USER_NAME = "Santo K Thomas"
USER_ID = "demo-user"  # an id for traces, not the name


def create_agent(env: Mapping[str, str]) -> Agent:
    """The scripted demo agent when ASK_AGENT_DEMO=1, else the real agent built from one bundle.

    The bundle is the folder in ASK_CLIENT_DIR, or the demo bundle that ships with the repo. A bad bundle
    stops the start with a message that names the file, instead of a stack trace.
    """
    if env.get("ASK_AGENT_DEMO") == "1":
        return DemoAgent()
    try:
        bundle = load_bundle(env.get("ASK_CLIENT_DIR") or None)
    except BundleError as problem:
        print(f"ask-agent cannot start: {problem}", file=sys.stderr)
        raise SystemExit(1) from problem
    return SanAgent(
        build_default_agent(bundle),
        user_name=env.get("ASK_USER_NAME", USER_NAME),
        user_id=env.get("ASK_USER_ID", USER_ID),
        bundle=bundle,
    )
