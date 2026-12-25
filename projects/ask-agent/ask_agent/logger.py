"""Logging for ask-agent: files call `get_logger(__name__)`, the server calls `setup_logging()`."""

import logging

ROOT = "ask_agent"


def get_logger(name: str) -> logging.Logger:
    """The logger for `name`. A short name such as "turn" is put under `ask_agent`."""
    if name == ROOT or name.startswith(f"{ROOT}."):
        return logging.getLogger(name)
    return logging.getLogger(f"{ROOT}.{name}")


def setup_logging(level: int = logging.INFO) -> None:
    """Show ask-agent's own log lines at `level`, in the server's terminal."""
    logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger(ROOT).setLevel(level)
