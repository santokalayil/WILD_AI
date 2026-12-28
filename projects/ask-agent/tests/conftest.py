"""Tests never send traces. The repo's env file turns tracing on when ask_agent is imported,
so these are set first. An already-set variable is not overwritten by that file."""

import os

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
