"""A tiny A2A agent to try a bundle's A2A sub-agent against, and to test with. It makes no network calls.

    uv run python examples/a2a_agent.py --port 8102

The agent upper-cases the text it is given. `behavior` makes it misbehave on purpose, for tests: "silent" finishes
with no reply, "fail" fails its task, "ask" asks for more input, "slow" takes five seconds.

The client calls this file's bundle code uses (from the installed a2a-sdk 1.4.1): `create_client(url, ClientConfig(...))`
or `ClientFactory(config).create(card)`, then `client.send_message(SendMessageRequest(message=...))`, an async iterator of
`StreamResponse` (`.message`, `.task`, `.status_update`, `.artifact_update`).
"""

import argparse
import asyncio

import uvicorn
from a2a.helpers import new_task_from_user_message, new_text_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from starlette.applications import Starlette


class ShoutExecutor(AgentExecutor):
    def __init__(self, behavior: str) -> None:
        self.behavior = behavior

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        text = context.get_user_input()
        if self.behavior == "shout":
            await event_queue.enqueue_event(new_text_message(text.upper()))  # one reply message, no task
            return
        task = new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        say = lambda words: updater.new_agent_message([new_text_part(words)])  # noqa: E731
        if self.behavior == "silent":
            await updater.complete()
        elif self.behavior == "fail":
            await updater.failed(say("the agent broke"))
        elif self.behavior == "ask":
            await updater.requires_input(say("Which city?"))
        elif self.behavior == "slow":
            await asyncio.sleep(5)
            await updater.complete(say(text.upper()))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task
        if task:
            await TaskUpdater(event_queue, task.id, task.context_id).cancel()


def create_app(url: str, behavior: str = "shout") -> Starlette:
    """The agent as an ASGI app. `url` is where it will be served, because the agent card has to say so."""
    card = AgentCard(
        name="shouter",
        description="Repeats a message in capital letters.",
        version="1.0.0",
        supported_interfaces=[AgentInterface(url=url, protocol_binding="JSONRPC", protocol_version="1.0")],
        capabilities=AgentCapabilities(streaming=False),
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=[AgentSkill(id="shout", name="Shout", description="Upper-cases the text.", tags=["text"])],
    )
    handler = DefaultRequestHandler(agent_executor=ShoutExecutor(behavior), task_store=InMemoryTaskStore(), agent_card=card)
    return Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, rpc_url="/")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8102)
    parser.add_argument("--behavior", default="shout", choices=["shout", "silent", "fail", "ask", "slow"])
    args = parser.parse_args()
    uvicorn.run(create_app(f"http://127.0.0.1:{args.port}", args.behavior), host="127.0.0.1", port=args.port)
