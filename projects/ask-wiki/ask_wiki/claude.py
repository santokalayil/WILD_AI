"""Claude Agent SDK adapter. Uses your Claude Code sign-in."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
    ResultMessage,
)

from ask_wiki.port import SYSTEM_PROMPT, Answer, WikiAgent

TOOLS = ["Read", "Grep", "Glob"]

class ClaudeWikiAgent(WikiAgent):
    def __init__(self, wiki_dir: str | Path, model: str = "haiku", max_turns: int = 6):
        super().__init__(wiki_dir, max_turns)
        self.model = model

    async def ask(self, question: str, metadata: Mapping[str, Any] | None = None) -> Answer:
        # metadata is for tracing; this adapter is not traced, so it is ignored.
        read: set[str] = set()
        result = None
        async with ClaudeSDKClient(options=self._options(read)) as client:
            await client.query(question)
            async for message in client.receive_response():
                if isinstance(message, ResultMessage):
                    result = message
        if result is None or result.subtype != "success" or result.is_error:
            reason = result.subtype if result else "no result"
            raise RuntimeError(f"No answer ({reason}). Try a higher max_turns.")
        return Answer(result.result or "", sorted(read), result.num_turns)

    def _options(self, read: set[str]) -> ClaudeAgentOptions:
        async def record(event, tool_use_id, context):
            path = self._resolve(event["tool_input"]["file_path"])
            read.add(str(path.relative_to(self.wiki_dir)))
            return {}

        return ClaudeAgentOptions(
            cwd=self.wiki_dir,
            model=self.model,
            max_turns=self.max_turns,
            system_prompt=SYSTEM_PROMPT,
            tools=TOOLS,
            allowed_tools=TOOLS,
            setting_sources=[],  # ignore the other project's settings and hooks
            strict_mcp_config=True,  # no connectors or MCP servers
            hooks={
                "PreToolUse": [HookMatcher(hooks=[self._guard])],
                "PostToolUse": [HookMatcher(matcher="Read", hooks=[record])],
            },
        )

    def _resolve(self, path: str) -> Path:
        return (self.wiki_dir / path).resolve()

    async def _guard(self, event, tool_use_id, context):
        """Deny every tool call that could reach outside the wiki folder."""
        if self._is_safe(event["tool_name"], event["tool_input"]):
            return {}
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": "Only reading inside the wiki is allowed.",
            }
        }

    def _is_safe(self, tool: str, tool_input: dict) -> bool:
        if tool not in TOOLS:
            return False
        if tool == "Read":
            path = tool_input.get("file_path")
        else:
            path = tool_input.get("path", ".")
        if not path or not self._resolve(path).is_relative_to(self.wiki_dir):
            return False
        if tool == "Glob":
            pattern = Path(tool_input.get("pattern", ""))
            if pattern.is_absolute() or ".." in pattern.parts:
                return False
        return True
