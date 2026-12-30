"""Run with: uv run --env-file <your env file> uvicorn ask_agent.server:app --port 9000

The model settings (Azure, through LiteLLM) come from environment variables, see the
example env file at the repo root.
`ASK_CLIENT_DIR` is the folder of the client bundle to serve (its profile, prompt, tools and sub-agents);
unset, the demo bundle that ships with the repo is used. See "Client bundles" in the README.
`ASK_USER_NAME` sets the name the `user_name` tool returns. `ASK_USER_ID` sets the user id recorded in LangSmith traces.
`ASK_AGENT_DEMO=1` serves the scripted demo agent instead, which needs no model and no env file.
"""

import os

from ask_agent.app import create_app
from ask_agent.logger import setup_logging
from ask_agent.startup import create_agent

setup_logging()

app = create_app(create_agent(os.environ))
