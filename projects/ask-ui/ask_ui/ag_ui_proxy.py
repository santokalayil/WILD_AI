"""A plain pass-through to the agent server's POST /ag-ui.

The page speaks AG-UI and the agent speaks AG-UI, so the relay in the middle has nothing to translate. It sends
the page's body on and the agent's answer back, in pieces as they arrive. It adds nothing and keeps nothing:
the agent holds the conversation (by thread id), the page holds what it shows. Only the body and the accept
header are forwarded, so nothing else the browser sent (cookies, credentials) reaches the agent.
"""

import logging

import httpx2
from fastapi.responses import JSONResponse, Response, StreamingResponse
from starlette.background import BackgroundTask

log = logging.getLogger("ask_ui")


class AgUiProxy:
    def __init__(
        self,
        base_url: str,
        *,
        timeout: httpx2.Timeout | None = None,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        # A reply can take a while (a model is thinking), so reading is allowed to be slow.
        self._timeout = timeout or httpx2.Timeout(connect=5, read=120, write=10, pool=5)
        self._transport = transport

    async def forward(self, body: bytes, accept: str | None) -> Response:
        """Send `body` to the agent and return its answer as it comes, whatever the status. The agent's own 422
        (for a run input it cannot use) is the page's to see; only an agent that cannot be reached is ours."""
        headers = {"content-type": "application/json"}
        if accept:
            headers["accept"] = accept
        client = httpx2.AsyncClient(timeout=self._timeout, transport=self._transport)
        try:
            request = client.build_request("POST", f"{self.base_url}/ag-ui", content=body, headers=headers)
            upstream = await client.send(request, stream=True)
        except httpx2.HTTPError:
            await client.aclose()
            log.exception("the agent server could not be reached")
            return JSONResponse({"detail": "Could not reach the agent server."}, status_code=502)

        async def close() -> None:
            await upstream.aclose()
            await client.aclose()

        return StreamingResponse(
            upstream.aiter_bytes(),  # decoded, because only the content type is passed on, not the encoding
            status_code=upstream.status_code,
            media_type=upstream.headers.get("content-type"),
            background=BackgroundTask(close),
        )
