"""Tests never send traces. The repo's env file turns tracing on when ask_agent is imported,
so these are set first. An already-set variable is not overwritten by that file."""

import os

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

# The demo bundle has two optional entries that point at example servers on localhost (ports 8101 and 8102). Whether
# something listens there depends on the machine, and the tests must not. So they use a copy of the demo bundle without
# those entries. This runs at import, before the test files are collected, because some of them load the bundle at import.
import atexit
import shutil
import tempfile
from pathlib import Path

from ask_agent.bundle import loader

OPTIONAL_MARK = "# --- Optional example servers."
_copy = Path(tempfile.mkdtemp(prefix="demo-bundle-"))
shutil.copytree(loader.DEMO_FOLDER, _copy, dirs_exist_ok=True)
_profile = _copy / "profile.toml"
_profile.write_text(_profile.read_text().split(OPTIONAL_MARK)[0])
atexit.register(shutil.rmtree, _copy, ignore_errors=True)
SHIPPED_DEMO = loader.DEMO_FOLDER  # the real folder, for the tests that are about its optional entries
loader.DEMO_FOLDER = _copy
