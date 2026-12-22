# ask-wiki

Ask questions about any wiki built with the `karpathy-llm-wiki` skill
(a folder with `index.md` and topic pages).

## Use

Sign in to Claude Code first. Then edit `try.py` and run:

```bash
uv run python try.py
```

In a notebook, or a REPL started with `python -m asyncio`:

```python
from ask_wiki.claude import ClaudeWikiAgent

agent = ClaudeWikiAgent(wiki_dir="/path/to/project/wiki", model="haiku", max_turns=6)
answer = await agent.ask("What do we know about X?")
print(answer.text, answer.sources, answer.turns)
```

Each question starts fresh and counts against your Claude plan limits. If
`ANTHROPIC_API_KEY` is set in your shell, it may bill the API instead.

## Other models (Deep Agents + LiteLLM)

```python
from ask_wiki.deep import DeepAgentsWikiAgent

agent = DeepAgentsWikiAgent(wiki_dir="/path/to/wiki", model="ollama_chat/qwen3-vl")
answer = await agent.ask("What do we know about X?")
```

`model` is any [LiteLLM model name](https://docs.litellm.ai/docs/providers) that
supports tool calling. A hosted model needs its provider's API key in your
environment and is billed by that provider; your Claude plan does not apply.
An Ollama model runs on your machine and needs `ollama serve`.

The pages the agent reads go to that provider. If LangSmith tracing is switched
on in your environment, they also go to LangSmith.

## Safety

Both adapters only read. The Claude one gets `Read`, `Grep` and `Glob`, with a
hook that denies paths outside the wiki. The Deep Agents one gets `ls`,
`read_file`, `glob` and `grep` over a read-only backend rooted at the wiki. The other project's Claude settings and MCP servers are not
loaded. The pages it reads are sent to Anthropic, so check that this is allowed
before pointing it at work or client material.

## Layout

- `ask_wiki/port.py`: `Answer` and `WikiAgent`, the interface every engine follows
- `ask_wiki/claude.py`: Claude Agent SDK adapter
- `ask_wiki/deep.py`: Deep Agents adapter

## Test

```bash
uv run pytest
```
