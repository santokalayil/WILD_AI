"""The agent server: one endpoint that streams a turn as server-sent events."""

from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field

from ask_agent.logger import get_logger
from ask_agent.port import Agent, Event, TextEvent

log = get_logger(__name__)


class Turn(BaseModel):
    """`message` is the user's text, or the JSON text of an A2UI action message."""

    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


def _sse(event: Event) -> ServerSentEvent:
    if isinstance(event, TextEvent):
        return ServerSentEvent(event="text", data={"text": event.text})
    return ServerSentEvent(event="a2ui", data=event.message)


def create_app(agent: Agent) -> FastAPI:
    app = FastAPI(title="ask-agent")

    @app.post("/turn", response_class=EventSourceResponse)
    async def turn(body: Turn) -> AsyncIterator[ServerSentEvent]:
        try:
            async for event in agent.run_turn(body.session_id, body.message):
                yield _sse(event)
        except Exception:
            log.exception("turn failed (session %s)", body.session_id)
            yield ServerSentEvent(event="error", data={"message": "The agent failed this turn."})
        yield ServerSentEvent(event="done", data={})

    return app
