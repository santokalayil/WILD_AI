"""LangChain Deep Agents adapter. Any model that LiteLLM supports."""

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

# Set before LiteLLM is imported: no automatic loading of local secret files,
# and no download of its price list.
os.environ.setdefault("LITELLM_MODE", "PRODUCTION")
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from deepagents.backends.protocol import EditResult, WriteResult
from langchain.agents.middleware import AgentMiddleware, ModelCallLimitMiddleware
from langchain.agents.middleware.model_call_limit import ModelCallLimitExceededError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage
from langchain_litellm import ChatLiteLLM

from ask_wiki.port import SYSTEM_PROMPT, Answer, WikiAgent

TOOLS = {"ls", "read_file", "glob", "grep"}

PATHS_NOTE = "\nFile paths start at the wiki folder, for example /index.md."


class ReadOnlyBackend(FilesystemBackend):
    """Deep Agents can save large results to files. Never let it touch the wiki."""

    def write(self, file_path, content):
        return WriteResult(error="The wiki is read-only.")

    def edit(self, file_path, old_string, new_string, replace_all=False):
        return EditResult(error="The wiki is read-only.")

    def delete(self, file_path):
        raise PermissionError("The wiki is read-only.")

    def upload_files(self, files):
        raise PermissionError("The wiki is read-only.")


class ReadOnlyTools(AgentMiddleware):
    """Offer only read tools, refuse any other call, and note pages read."""

    def __init__(self):
        super().__init__()
        self.sources: set[str] = set()

    async def awrap_model_call(self, request, handler):
        tools = [t for t in request.tools if getattr(t, "name", None) in TOOLS]
        return await handler(request.override(tools=tools))

    async def awrap_tool_call(self, request, handler):
        call = request.tool_call
        if call["name"] not in TOOLS:
            return ToolMessage(
                f"Tool {call['name']} is not allowed.",
                tool_call_id=call["id"],
                status="error",
            )
        try:
            result = await handler(request)
        except (ValueError, OSError):  # for example, a link leaving the wiki
            return ToolMessage(
                "That path is not allowed.", tool_call_id=call["id"], status="error"
            )
        if call["name"] == "read_file" and isinstance(result, ToolMessage):
            failed = result.status == "error" or str(result.content).startswith("Error")
            if not failed:
                self.sources.add(call["args"]["file_path"].lstrip("/"))
        return result


class PlainUsageChatLiteLLM(ChatLiteLLM):
    """ChatLiteLLM keeps LiteLLM's own usage object in each reply. LangChain's
    tracer cannot convert it cleanly and prints serializer warnings on every call.
    Store the token counts as a plain dict instead."""

    def _create_chat_result(self, response, **params):
        result = super()._create_chat_result(response, **params)
        usage = (result.llm_output or {}).get("token_usage")
        if hasattr(usage, "model_dump"):
            result.llm_output["token_usage"] = usage.model_dump()
        return result


def _litellm(name: str) -> ChatLiteLLM:
    # Ollama's small default context cannot hold the agent's instructions and pages.
    options = {"num_ctx": 16384} if name.startswith("ollama") else {}
    return PlainUsageChatLiteLLM(model=name, model_kwargs=options)


class DeepAgentsWikiAgent(WikiAgent):
    def __init__(
        self,
        wiki_dir: str | Path,
        model: str | BaseChatModel,
        max_turns: int = 10,
    ):
        """`model` is a LiteLLM name, such as "ollama_chat/qwen3-vl" or
        "openai/<name>". LiteLLM reads API keys from environment variables."""
        super().__init__(wiki_dir, max_turns)
        self.model = _litellm(model) if isinstance(model, str) else model
        self.last_messages: list = []  # for debugging the last question

    def _run_config(self, metadata: Mapping[str, Any] | None = None) -> dict:
        """Labels for tracing. Only used when LangSmith tracing is switched on.
        Caller metadata is added to ours, and wins on a clash. LangChain copies
        it onto every child run."""
        return {
            "run_name": "ask-wiki",
            "tags": ["ask-wiki", "deepagents"],
            "metadata": {
                "wiki": self.wiki_dir.parent.name,
                "max_turns": self.max_turns,
                **(metadata or {}),
            },
        }

    async def ask(self, question: str, metadata: Mapping[str, Any] | None = None) -> Answer:
        guard = ReadOnlyTools()
        agent = create_deep_agent(
            model=self.model,
            backend=ReadOnlyBackend(root_dir=self.wiki_dir, virtual_mode=True),
            system_prompt=SYSTEM_PROMPT + PATHS_NOTE,
            middleware=[
                guard,
                ModelCallLimitMiddleware(run_limit=self.max_turns, exit_behavior="error"),
            ],
        )
        try:
            state = await agent.ainvoke(
                {"messages": [{"role": "user", "content": question}]},
                config=self._run_config(metadata),
            )
        except ModelCallLimitExceededError as error:
            raise RuntimeError("No answer. Try a higher max_turns.") from error
        self.last_messages = state["messages"]
        turns = sum(m.type == "ai" for m in self.last_messages)
        return Answer(self.last_messages[-1].text, sorted(guard.sources), turns)
