"""Run a coroutine from code that is not async, even when this thread already has a running loop."""

import asyncio
import concurrent.futures
from collections.abc import Coroutine
from typing import Any, TypeVar

T = TypeVar("T")


def run_sync(coroutine: Coroutine[Any, Any, T]) -> T:
    """`asyncio.run`, but inside a running loop it runs on a worker thread with its own loop instead of failing.

    uvicorn imports the app inside its loop, and a sync tool call can be made from one, so both need this."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coroutine)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coroutine).result()
