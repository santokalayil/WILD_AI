"""Playground: change the values, then run `uv run python try.py`."""

import asyncio
from pathlib import Path

from ask_wiki.claude import ClaudeWikiAgent

WIKI_DIR = Path(__file__).resolve().parents[2] / "wiki"  # this repo's wiki
QUESTION = "What is the story about shredded documents?"


async def main():
    agent = ClaudeWikiAgent(wiki_dir=WIKI_DIR, model="haiku", max_turns=6)
    answer = await agent.ask(QUESTION)
    print(answer.text)
    print("\nRead:", answer.sources)
    print("Turns:", answer.turns)


asyncio.run(main())
