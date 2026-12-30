"""Run a small ASGI app on a free localhost port for a test, and stop it afterwards."""

import threading
import time
from contextlib import contextmanager

import uvicorn


@contextmanager
def running(app, port: int = 0):
    """Serve `app` with uvicorn on 127.0.0.1 in a thread. Yields the port (a free one when `port` is 0)."""
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if not thread.is_alive() or time.monotonic() > deadline:
            raise RuntimeError("the test server did not start")
        time.sleep(0.01)
    try:
        yield server.servers[0].sockets[0].getsockname()[1]
    finally:
        server.should_exit = True
        thread.join(timeout=10)
