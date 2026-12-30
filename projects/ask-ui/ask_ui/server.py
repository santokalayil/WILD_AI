"""Run with: uv run uvicorn ask_ui.server:app --reload

Set AGENT_URL (default http://localhost:9000) to the agent server. To try the page without a model, start ask-agent with
ASK_AGENT_DEMO=1 (a scripted demo agent) and point AGENT_URL at it.
"""

import os
from pathlib import Path

from ask_ui.app import create_app
from ask_ui.config import ag_ui_proxy_from_env

app = create_app(
    ag_ui_proxy_from_env(os.environ),
    frontend_dir=Path(__file__).parent.parent / "frontend" / "dist",
)
