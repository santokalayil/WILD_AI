"""Run with: uv run uvicorn ask_ui.server:app --reload

Set AGENT_URL (for example http://localhost:9000) to use a separate agent server;
without it the built-in demo agent answers.
"""

import os
from pathlib import Path

from ask_ui.app import create_app
from ask_ui.config import ag_ui_proxy_from_env, runner_from_env

app = create_app(
    runner_from_env(os.environ),
    frontend_dir=Path(__file__).parent.parent / "frontend" / "dist",
    ag_ui=ag_ui_proxy_from_env(os.environ),
)
