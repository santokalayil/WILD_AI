import logging

from ask_agent.logger import get_logger, setup_logging


def test_get_logger_returns_a_logger_with_the_given_name():
    log = get_logger("ask_agent.something")
    assert isinstance(log, logging.Logger) and log.name == "ask_agent.something"


def test_the_same_name_gives_the_same_logger():
    assert get_logger("ask_agent.x") is get_logger("ask_agent.x")


def test_a_short_name_is_put_under_ask_agent():
    assert get_logger("turn").name == "ask_agent.turn"


def test_setup_logging_turns_on_info_for_ask_agent_only():
    setup_logging()
    assert get_logger("ask_agent.x").getEffectiveLevel() == logging.INFO
