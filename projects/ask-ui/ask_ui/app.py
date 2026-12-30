"""The web app: one endpoint that streams a turn as server-sent events."""

import json
import logging
from collections.abc import AsyncIterable, AsyncIterator
from pathlib import Path
from typing import Any

from a2ui.core.schema.v1_0 import A2uiRendererActionMessage, A2uiRendererCapabilities, RendererToAgentMessage
from a2ui.rpc import RendererToAgentMessageProcessor
from fastapi import FastAPI, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field, TypeAdapter, field_validator, model_validator

from ask_ui.ag_ui_proxy import AgUiProxy
from ask_ui.port import A2uiEvent, Event, StatusEvent, TextDelta, TextEvent, TurnRunner
from ask_ui.reply import CATALOG, as_dict

log = logging.getLogger("ask_ui")
_RENDERER_MESSAGE = TypeAdapter(RendererToAgentMessage)


class AgentRequest(BaseModel):
    """Exactly one of `text` (the user typed) or `renderer_message` (the user clicked)."""

    session_id: str = Field(min_length=1)
    text: str | None = None
    renderer_message: dict[str, Any] | None = None
    # What the page can draw this turn; the spec scopes capabilities to one message, so it is sent every time.
    renderer_capabilities: dict[str, Any] | None = None

    @field_validator("renderer_capabilities")
    @classmethod
    def _is_a_capabilities_object(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is not None:
            A2uiRendererCapabilities.model_validate(value)  # raises, so the client gets a 422
        return value

    @field_validator("renderer_message")
    @classmethod
    def _is_a_renderer_message(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is not None:
            _RENDERER_MESSAGE.validate_python(value)  # raises, so the client gets a 422
        return value

    @model_validator(mode="after")
    def _exactly_one(self) -> "AgentRequest":
        if (self.text is None) == (self.renderer_message is None):
            raise ValueError("send exactly one of `text` or `renderer_message`")
        return self


def _sse(event: Event) -> ServerSentEvent:
    if isinstance(event, TextEvent):
        return ServerSentEvent(event="text", data={"text": event.text})
    if isinstance(event, TextDelta):
        return ServerSentEvent(event="text_delta", data={"id": event.id, "text": event.text})
    if isinstance(event, StatusEvent):
        return ServerSentEvent(event="status", data={"text": event.text})
    return ServerSentEvent(event="a2ui", data=event.message)


async def _turn(runner: TurnRunner, req: AgentRequest) -> AsyncIterator[Event]:
    if req.text is not None:
        async for event in runner.run_turn(
            req.session_id, req.text, renderer_capabilities=req.renderer_capabilities
        ):
            yield event
        return

    # A click (or another renderer message). Actions go to the agent as JSON text,
    # the way the A2UI agent guide does it; everything else is handled in code.
    actions: list[A2uiRendererActionMessage] = []
    processor = RendererToAgentMessageProcessor(
        [CATALOG], on_action=lambda action: actions.append(action)
    )
    result = await processor.process_message(req.renderer_message)
    for reply in result.replies:
        yield A2uiEvent(as_dict(reply))
    for action in actions:
        payload = action.model_dump(by_alias=True, exclude_unset=True)
        async for event in runner.run_turn(
            req.session_id, json.dumps(payload), renderer_capabilities=req.renderer_capabilities
        ):
            yield event


def create_app(runner: TurnRunner, frontend_dir: Path | None = None, ag_ui: AgUiProxy | None = None) -> FastAPI:
    app = FastAPI(title="ask-ui")

    @app.post("/api/agent", response_class=EventSourceResponse)
    async def agent(req: AgentRequest) -> AsyncIterable[ServerSentEvent]:
        try:
            async for event in _turn(runner, req):
                yield _sse(event)
        except Exception:
            log.exception("turn failed for session %s", req.session_id)
            yield ServerSentEvent(event="error", data={"message": "The agent failed this turn."})
        yield ServerSentEvent(event="done", data={})

    if ag_ui is not None:  # only when there is an agent server that speaks AG-UI; the demo agent does not

        @app.post("/api/ag-ui")
        async def ag_ui_route(request: Request):
            return await ag_ui.forward(await request.body(), request.headers.get("accept"))

    # Last, so the API routes win: the built React app and its index.html fallback.
    if frontend_dir is not None and Path(frontend_dir).is_dir():
        app.frontend("/", directory=frontend_dir, fallback="index.html")
    return app
