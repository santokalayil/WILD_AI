"""The web app: a relay between the page and the agent server, plus the built page.

The page and the agent server both speak AG-UI, so the relay translates nothing and keeps nothing (see `AgUiProxy`).
"""

from pathlib import Path

from fastapi import FastAPI, Request

from ask_ui.ag_ui_proxy import AgUiProxy


def create_app(ag_ui: AgUiProxy, frontend_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="ask-ui")

    @app.post("/api/ag-ui")
    async def ag_ui_route(request: Request):
        return await ag_ui.forward(await request.body(), request.headers.get("accept"))

    # Last, so the API route wins: the built React app and its index.html fallback.
    if frontend_dir is not None and Path(frontend_dir).is_dir():
        app.frontend("/", directory=frontend_dir, fallback="index.html")
    return app
