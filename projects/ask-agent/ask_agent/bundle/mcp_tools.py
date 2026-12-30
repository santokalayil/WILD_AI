"""Tools from MCP servers, for a bundle's `[[mcp_servers]]`.

Only the tools on a server's allow-list are used, each renamed `<server>_<tool>` so two servers cannot clash and the
model (and the status line) can tell where a tool lives. The server's own tool descriptions are what the model reads,
so an allow-list is also how a client limits what an MCP server can make the agent do.

Each call opens its own short connection. The agent's bundle is loaded on a loop of its own and the server runs on
another, so a connection kept open from start-up would belong to a loop that is gone. A connection per call also
means a server that restarts does not leave the agent holding a dead session.

The `mcp` client is used directly: `langchain-mcp-adapters` 0.3.1 does not import against `mcp` 2.x.
"""

import asyncio
import json
import os
import re
from collections.abc import Mapping, Sequence
from contextlib import asynccontextmanager
from typing import Any

import httpx2
from langchain_core.tools import BaseTool, StructuredTool
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from ask_agent.bundle.profile import BundleError, McpServerSpec
from ask_agent.bundle.runsync import run_sync
from ask_agent.logger import get_logger
from ask_agent.progress import labeled

logger = get_logger(__name__)

TOOL_NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")  # what model providers accept as a tool name
# The timeouts the mcp package uses for its own HTTP client: a server may hold a response stream open for a long time.
HTTP_TIMEOUT = httpx2.Timeout(30.0, read=300.0)


def _headers(spec: McpServerSpec, env: Mapping[str, str]) -> dict[str, str]:
    """The request headers, read from the environment. A missing variable is named; a value is never printed."""
    headers: dict[str, str] = {}
    for header, variable in spec.headers_env.items():
        value = env.get(variable)
        if not value:
            raise BundleError(f"MCP server {spec.name!r}: the environment variable {variable} is not set (it holds the {header} header)")
        headers[header] = value
    return headers


@asynccontextmanager
async def _connected(spec: McpServerSpec, headers: dict[str, str]):
    async with httpx2.AsyncClient(headers=headers, timeout=HTTP_TIMEOUT) as http:
        async with Client(streamable_http_client(spec.url, http_client=http)) as client:
            yield client


async def _list_tools(spec: McpServerSpec, headers: dict[str, str]) -> list[Any]:
    async with asyncio.timeout(spec.timeout_seconds):
        async with _connected(spec, headers) as client:
            tools: list[Any] = []
            cursor = None
            while True:
                page = await client.list_tools(cursor=cursor)
                tools.extend(page.tools)
                cursor = page.next_cursor
                if not cursor:
                    return tools


def _cause(problem: BaseException) -> str:
    """The type of the error that really happened: a failed connection arrives wrapped in an ExceptionGroup."""
    while isinstance(problem, BaseExceptionGroup) and problem.exceptions:
        problem = problem.exceptions[0]
    return type(problem).__name__


def _text_of(result: Any) -> str:
    parts = [block.text if getattr(block, "text", None) is not None else f"[{block.type} content is not shown]" for block in result.content]
    if not parts and result.structured_content is not None:
        parts.append(json.dumps(result.structured_content))
    text = "\n".join(parts) or "(the tool returned nothing)"
    return f"The tool reported an error: {text}" if result.is_error else text


def _tool(spec: McpServerSpec, headers: dict[str, str], remote: Any) -> BaseTool:
    name = f"{spec.name}_{remote.name}"
    if not TOOL_NAME.match(name):
        raise BundleError(f"MCP server {spec.name!r}: {name!r} is not a usable tool name (letters, digits, - and _ only, 64 at most)")

    async def call(**arguments: Any) -> str:
        # A failed call is text for the model, not an exception: one slow or broken server must not end the user's turn.
        try:
            async with asyncio.timeout(spec.timeout_seconds):
                async with _connected(spec, headers) as client:
                    return _text_of(await client.call_tool(remote.name, arguments))
        except TimeoutError:
            return f"The tool {name} timed out after {spec.timeout_seconds:g} seconds."
        except Exception as problem:  # the type only: a message can carry a url or a header
            logger.warning("MCP tool %s failed: %s", name, _cause(problem))
            return f"The tool {name} could not be reached. Say so to the user instead of guessing its answer."

    def call_sync(**arguments: Any) -> str:
        return run_sync(call(**arguments))

    tool = StructuredTool(
        name=name,
        description=remote.description or f"The {remote.name} tool of the {spec.name} server.",
        args_schema=remote.input_schema,
        coroutine=call,
        func=call_sync,
    )
    return labeled(f"Using {spec.name}: {remote.name}")(tool)


async def _load_one(spec: McpServerSpec, env: Mapping[str, str]) -> list[BaseTool]:
    headers = _headers(spec, env)  # a missing variable is a mistake in the bundle, even for an optional server
    try:
        offered = {tool.name: tool for tool in await _list_tools(spec, headers)}
    except Exception as problem:
        reason = f"MCP server {spec.name!r} could not be reached ({_cause(problem)})"
        if spec.optional:
            logger.warning("%s; it is optional, so its tools are left out", reason)
            return []
        raise BundleError(reason) from None
    missing = [name for name in spec.tools if name not in offered]
    if missing:
        reason = f"MCP server {spec.name!r} does not offer the tool {missing[0]!r} (it offers: {', '.join(sorted(offered)) or 'nothing'})"
        if spec.optional:
            logger.warning("%s; it is optional, so its tools are left out", reason)
            return []
        raise BundleError(reason)
    return [_tool(spec, headers, offered[name]) for name in spec.tools]


async def load_mcp_tools(servers: Sequence[McpServerSpec], env: Mapping[str, str] = os.environ) -> list[BaseTool]:
    """The allow-listed tools of every server, named `<server>_<tool>`, in the order the profile lists them."""
    tools: list[BaseTool] = []
    for spec in servers:
        tools.extend(await _load_one(spec, env))
    return tools
