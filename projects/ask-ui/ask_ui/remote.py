"""An adapter that sends each turn to a separate agent server (ask-agent) over HTTP."""

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx2

from ask_ui.port import A2uiEvent, Event, StatusEvent, TextDelta, TextEvent, TurnRunner


class AgentServerError(Exception):
    """The agent server could not be reached, answered badly, or reported a failure."""


async def read_sse(lines: AsyncIterator[str]) -> AsyncIterator[tuple[str, Any]]:
    """Yield (event name, parsed data) for each complete server-sent event."""
    name, data = "message", []
    async for line in lines:
        if line == "":
            if data:
                yield name, json.loads("\n".join(data))
            name, data = "message", []
        elif line.startswith(":"):
            continue  # comment, such as a keep-alive
        else:
            field, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if field == "event":
                name = value
            elif field == "data":
                data.append(value)


class RemoteTurnRunner(TurnRunner):
    def __init__(
        self,
        base_url: str,
        *,
        timeout: httpx2.Timeout | None = None,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        # Replies can take a while (a model is thinking), so reading is allowed to be slow.
        self._timeout = timeout or httpx2.Timeout(connect=5, read=120, write=10, pool=5)
        self._transport = transport

    async def run_turn(
        self, session_id: str, message: str, renderer_capabilities: dict[str, Any] | None = None
    ) -> AsyncIterator[Event]:
        body: dict[str, Any] = {"session_id": session_id, "message": message}
        if renderer_capabilities is not None:
            body["renderer_capabilities"] = renderer_capabilities
        try:
            async with httpx2.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                async with client.stream("POST", f"{self.base_url}/turn", json=body) as response:
                    if response.status_code != 200:
                        raise AgentServerError(f"The agent server answered {response.status_code}.")
                    async for name, data in read_sse(response.aiter_lines()):
                        if name == "text":
                            yield TextEvent(data["text"])
                        elif name == "text_delta":
                            yield TextDelta(data["id"], data["text"])
                        elif name == "status":
                            yield StatusEvent(data["text"])
                        elif name == "a2ui":
                            yield A2uiEvent(data)
                        elif name == "error":
                            raise AgentServerError(data.get("message", "The agent reported an error."))
                        elif name == "done":
                            return
        except httpx2.HTTPError as exc:
            raise AgentServerError(f"Could not talk to the agent server: {exc!r}") from exc
