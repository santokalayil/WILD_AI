"""The agent server: POST /turn streams a turn as our own server-sent events; POST /ag-ui streams it as AG-UI."""

from collections.abc import AsyncIterator
from typing import Any, assert_never

from a2ui.core.schema.v1_0 import A2uiRendererCapabilities
from ag_ui.core import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field, field_validator

from ask_agent.ag_ui import last_user_text, renderer_capabilities, resume_answers, run_events
from ask_agent.logger import get_logger
from ask_agent.port import A2uiEvent, Agent, Event, InterruptEvent, StatusEvent, TextDelta, TextEvent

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


def _sse(event: Event) -> ServerSentEvent | None:
    """Our own stream's form of an event, or None for one it has no event for. Every type is named here on purpose:
    a new type reaches `assert_never` and fails the turn loudly, instead of being sent as something it is not."""
    if isinstance(event, TextEvent):
        return ServerSentEvent(event="text", data={"text": event.text})
    if isinstance(event, TextDelta):
        return ServerSentEvent(event="text_delta", data={"id": event.id, "text": event.text})
    if isinstance(event, StatusEvent):
        return ServerSentEvent(event="status", data={"text": event.text})
    if isinstance(event, A2uiEvent):
        return ServerSentEvent(event="a2ui", data=event.message)
    if isinstance(event, InterruptEvent):
        return None  # this stream has no event for it: the form was sent, and the click is the answer
    assert_never(event)


def create_app(agent: Agent) -> FastAPI:
    app = FastAPI(title="ask-agent")

    @app.post("/turn", response_class=EventSourceResponse)
    async def turn(body: Turn) -> AsyncIterator[ServerSentEvent]:
        try:
            async for event in agent.run_turn(
                body.session_id, body.message, renderer_capabilities=body.renderer_capabilities
            ):
                sent = _sse(event)
                if sent is not None:
                    yield sent
        except Exception:
            log.exception("turn failed (session %s)", body.session_id)
            yield ServerSentEvent(event="error", data={"message": "The agent failed this turn."})
        yield ServerSentEvent(event="done", data={})

    @app.post("/ag-ui")
    async def ag_ui(body: RunAgentInput, request: Request) -> StreamingResponse:
        """The same agent over AG-UI; the old /turn stream stays as it is."""
        try:
            capabilities = renderer_capabilities(body)
            answers = resume_answers(body)  # the answers to a paused run, if this run is one
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        text = "" if answers is not None else last_user_text(body)
        if text is None:
            raise HTTPException(status_code=422, detail="The run input has no user message and no resume.")
        encoder = EventEncoder(accept=request.headers.get("accept"))

        async def stream() -> AsyncIterator[str]:
            async for event in run_events(agent, body, text, capabilities, answers):
                yield encoder.encode(event)

        return StreamingResponse(stream(), media_type=encoder.get_content_type())

    return app
