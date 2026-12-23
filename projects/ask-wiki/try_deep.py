"""Playground for the Deep Agents adapter with Azure OpenAI.

Run from projects/ask-wiki, with your env file loaded by uv:
    uv run --env-file ../../<your env file> python try_deep.py

Needs AZURE_API_KEY, AZURE_API_BASE and AZURE_API_VERSION in the environment.
Prints no secrets, but check the output before sharing it.
"""

import asyncio
import os
import time
from pathlib import Path

from ask_wiki.deep import DeepAgentsWikiAgent

DEPLOYMENT = "gpt-6-luna"  # the name you gave it in Azure, not the model
WIKI_DIR = Path(__file__).resolve().parents[2] / "wiki"
QUESTION = "What is the story about shredded documents?"

REQUIRED = ["AZURE_API_KEY", "AZURE_API_BASE", "AZURE_API_VERSION"]


async def main():
    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        raise SystemExit(f"Missing in environment: {', '.join(missing)}")
    if DEPLOYMENT == "your-deployment-name":
        raise SystemExit("Edit DEPLOYMENT in try_deep.py first.")

    agent = DeepAgentsWikiAgent(wiki_dir=WIKI_DIR, model=f"azure/{DEPLOYMENT}", max_turns=10)
    start = time.time()
    answer = await agent.ask(QUESTION)

    print(answer.text)
    print("\nRead:", answer.sources)
    print("Turns:", answer.turns, "| Seconds:", round(time.time() - start))
    calls = [c["name"] for m in agent.last_messages if m.type == "ai" for c in m.tool_calls]
    print("Tool calls:", calls)


asyncio.run(main())
