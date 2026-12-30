"""The agent server: POST /ag-ui runs a turn and streams it as AG-UI events."""

from collections.abc import AsyncIterator

from ag_ui.core import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from ask_agent.ag_ui import last_user_text, renderer_capabilities, resume_answers, run_events
from ask_agent.port import Agent


def create_app(agent: Agent) -> FastAPI:
    app = FastAPI(title="ask-agent")

    @app.post("/ag-ui")
    async def ag_ui(body: RunAgentInput, request: Request) -> StreamingResponse:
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
