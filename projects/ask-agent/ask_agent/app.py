"""The agent server: one endpoint that streams a turn as server-sent events."""

from collections.abc import AsyncIterator
from typing import Any

from a2ui.core.schema.v1_0 import A2uiRendererCapabilities
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field, field_validator

from ask_agent.logger import get_logger
from ask_agent.port import Agent, Event, StatusEvent, TextDelta, TextEvent

log = get_logger(__name__)


class Turn(BaseModel):
    """`message` is the user's text, or the JSON text of an A2UI action message."""

    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1)
    renderer_capabilities: dict[str, Any] | None = None  # what the client can draw this turn

    @field_validator("renderer_capabilities")
    @classmethod
    def _is_a_capabilities_object(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is not None:
            A2uiRendererCapabilities.model_validate(value)  # raises, so the client gets a 422
        return value


def _sse(event: Event) -> ServerSentEvent:
    if isinstance(event, TextEvent):
        return ServerSentEvent(event="text", data={"text": event.text})
    if isinstance(event, TextDelta):
        return ServerSentEvent(event="text_delta", data={"id": event.id, "text": event.text})
    if isinstance(event, StatusEvent):
        return ServerSentEvent(event="status", data={"text": event.text})
    return ServerSentEvent(event="a2ui", data=event.message)


def create_app(agent: Agent) -> FastAPI:
    app = FastAPI(title="ask-agent")

    @app.post("/turn", response_class=EventSourceResponse)
    async def turn(body: Turn) -> AsyncIterator[ServerSentEvent]:
        try:
            async for event in agent.run_turn(
                body.session_id, body.message, renderer_capabilities=body.renderer_capabilities
            ):
                yield _sse(event)
        except Exception:
            log.exception("turn failed (session %s)", body.session_id)
            yield ServerSentEvent(event="error", data={"message": "The agent failed this turn."})
        yield ServerSentEvent(event="done", data={})

    return app
