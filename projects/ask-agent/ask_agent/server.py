"""Run with: uv run --env-file <your env file> uvicorn ask_agent.server:app --port 9000

The model settings (Azure, through LiteLLM) come from environment variables, see the
example env file at the repo root. `ASK_USER_NAME` sets the name the `user_name` tool returns.
`ASK_USER_ID` sets the user id recorded in LangSmith traces.
`ASK_AGENT_DEMO=1` serves the scripted demo agent instead, which needs no model and no env file.
"""

import os

from ask_agent.app import create_app
from ask_agent.demo import DemoAgent
from ask_agent.logger import setup_logging
from ask_agent.san_agent import SanAgent, build_default_agent

setup_logging()

# Hard-coded until the name and the id come from the sign-in token.
USER_NAME = "Santo K Thomas"
USER_ID = "demo-user"  # an id for traces, not the name

if os.environ.get("ASK_AGENT_DEMO") == "1":
    agent = DemoAgent()
else:
    agent = SanAgent(
        build_default_agent(),
        user_name=os.environ.get("ASK_USER_NAME", USER_NAME),
        user_id=os.environ.get("ASK_USER_ID", USER_ID),
    )

app = create_app(agent)
