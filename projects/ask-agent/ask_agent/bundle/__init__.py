"""Client bundles: a folder that says what this agent is (prompt, features, tools, sub-agents).

Import from the submodules (`ask_agent.bundle.loader`, `.profile`, `.parts`). This file imports nothing on
purpose: `ask_agent.features` needs `.profile`, and the loader needs `ask_agent.features`, so eager imports
here would make a circle.
"""
