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

The pages the agent reads go to that provider.

### Tracing (optional, Deep Agents only)

To see each step of a question in LangSmith, set these in your environment
(for example in your own env file) before running:

```
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=<your region's API URL>
LANGSMITH_API_KEY=your-key
LANGSMITH_AGENT_ID=<id of the agent you registered in LangSmith>
LANGSMITH_AGENT_ENVIRONMENT=local
```

This is for an agent-based LangSmith workspace. Register the agent once in
LangSmith to get its ID, and do not also set `LANGSMITH_PROJECT`. In a
project-based workspace, set `LANGSMITH_PROJECT=ask-wiki` instead of the two
agent lines.

Runs are tagged `ask-wiki` and `deepagents`, with the name of the folder that
holds the wiki. A trace contains your question, every page the agent reads and
the answer, all stored at LangSmith. Leave tracing off for private or work
wikis. It is off unless you turn it on. The Claude adapter is not traced.

To group questions into one conversation or session in LangSmith, pass labels
with the question:

```python
from ask_wiki.labels import trace_labels

answer = await agent.ask(
    "What is the story about shredded documents?",
    metadata=trace_labels(session_id=session_id, task_id=task_id, user_id=user_id),
)
```

`trace_labels` uses fixed key names, so a typo cannot stop the grouping. The
session ID becomes `thread_id`, the key LangSmith groups on, and it is copied
onto every run of that question. Task and user are optional labels you can
filter on. You can also pass any plain dict as `metadata`. Labels go to
LangSmith with the trace, so keep secrets, names and account numbers out of
them and use opaque IDs. The Claude adapter accepts `metadata` and ignores it.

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
