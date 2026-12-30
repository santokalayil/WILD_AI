"""Remote A2A agents as sub-agents, for a bundle's `[[subagents]]` with `kind = "a2a"`.

The main agent hands a task to the remote agent through Deep Agents' `task` tool and reads back one answer. Each sub-agent
is a small runnable that takes the task text (the last human message), sends it to the remote agent, waits for the final
reply, and returns it as one AIMessage. Whatever goes wrong (a timeout, a failed task, an empty reply, a server that went
away) comes back as a short sentence for the model to relay, never as an exception: one broken remote agent must not end
the user's turn. An agent that asks for more input is returned as its question; carrying on that conversation is out of scope.

The agent card is read once at start, so a wrong address or an agent that speaks no transport this client uses stops the
start (or is skipped with a warning when `optional`). Each call then opens its own short connection, like the MCP tools.

The calls (a2a-sdk 1.4.1): `A2ACardResolver(http, url).get_agent_card()`, then `ClientFactory(ClientConfig(httpx_client=http,
streaming=False)).create(card)`, then `client.send_message(SendMessageRequest(message=...))`, an async iterator of
`StreamResponse` that holds a `message` or a `task`.
"""

import asyncio
import os
from collections.abc import Mapping, Sequence
from typing import Any

import httpx
from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
from a2a.helpers import get_artifact_text, get_message_text, new_text_message
from a2a.types import Role, SendMessageRequest, TaskState
from deepagents import CompiledSubAgent
from langchain_core.messages import AIMessage, AnyMessage
from langchain_core.runnables import RunnableLambda

from ask_agent.bundle.profile import A2aSubAgentSpec, BundleError
from ask_agent.bundle.remote import cause, headers_from_env
from ask_agent.bundle.runsync import run_sync
from ask_agent.logger import get_logger

logger = get_logger(__name__)

HTTP_TIMEOUT = httpx.Timeout(30.0, read=300.0)  # our own overall time limit is what really bounds a call


def _task_text(messages: Sequence[AnyMessage]) -> str:
    """The task the main agent wrote: its last human message."""
    return next((message.text.strip() for message in reversed(messages) if message.type == "human"), "")


async def _read_card(spec: A2aSubAgentSpec, headers: dict[str, str]):
    async with asyncio.timeout(spec.timeout_seconds):
        async with httpx.AsyncClient(headers=headers, timeout=HTTP_TIMEOUT) as http:
            card = await A2ACardResolver(http, spec.url).get_agent_card()
            ClientFactory(ClientConfig(httpx_client=http, streaming=False)).create(card)  # fails now if no usable transport
            return card


def _answer(name: str, response: Any) -> str:
    """The text for the main agent, from the one response (a message, or a task and its final state)."""
    if response is None:
        return f"The remote agent {name} sent no reply."
    if response.HasField("message"):
        return get_message_text(response.message).strip() or f"The remote agent {name} sent an empty reply."
    task = response.task
    state = task.status.state
    said = get_message_text(task.status.message).strip() if task.status.HasField("message") else ""
    if state == TaskState.TASK_STATE_COMPLETED:
        artifacts = "\n".join(text for text in (get_artifact_text(a).strip() for a in task.artifacts) if text)
        return artifacts or said or f"The remote agent {name} finished without a reply."
    if state == TaskState.TASK_STATE_INPUT_REQUIRED:
        return said or f"The remote agent {name} needs more input but did not say what."
    if state == TaskState.TASK_STATE_AUTH_REQUIRED:
        return f"The remote agent {name} needs sign-in, which this agent cannot do."
    verb = {
        TaskState.TASK_STATE_FAILED: "failed",
        TaskState.TASK_STATE_REJECTED: "rejected the task",
        TaskState.TASK_STATE_CANCELED: "cancelled the task",
    }.get(state, "did not finish the task")
    return f"The remote agent {name} {verb}: {said or 'no reason was given'}."


async def _ask(spec: A2aSubAgentSpec, card: Any, headers: dict[str, str], text: str) -> str:
    async with httpx.AsyncClient(headers=headers, timeout=HTTP_TIMEOUT) as http:
        client = ClientFactory(ClientConfig(httpx_client=http, streaming=False)).create(card)
        try:
            request = SendMessageRequest(message=new_text_message(text, role=Role.ROLE_USER))
            last = None
            async for response in client.send_message(request):
                last = response
            return _answer(spec.name, last)
        finally:
            await client.close()


def _subagent(spec: A2aSubAgentSpec, card: Any, headers: dict[str, str]) -> CompiledSubAgent:
    async def run(state: dict[str, Any]) -> dict[str, Any]:
        text = _task_text(state.get("messages", []))
        if not text:
            return {"messages": [AIMessage(f"The remote agent {spec.name} was given no task text.")]}
        try:
            async with asyncio.timeout(spec.timeout_seconds):
                answer = await _ask(spec, card, headers, text)
        except TimeoutError:
            answer = f"The remote agent {spec.name} timed out after {spec.timeout_seconds:g} seconds."
        except Exception as problem:  # the type only: a message can carry a url or a header
            logger.warning("A2A sub-agent %s failed: %s", spec.name, cause(problem))
            answer = f"The remote agent {spec.name} could not be reached. Say so to the user instead of guessing its answer."
        return {"messages": [AIMessage(answer)]}

    def run_in_thread(state: dict[str, Any]) -> dict[str, Any]:
        return run_sync(run(state))

    return {"name": spec.name, "description": spec.description, "runnable": RunnableLambda(run_in_thread, afunc=run, name=spec.name)}


async def _build_one(spec: A2aSubAgentSpec, env: Mapping[str, str]) -> CompiledSubAgent | None:
    headers = headers_from_env(f"A2A sub-agent {spec.name!r}", spec.headers_env, env)  # a mistake in the bundle even if optional
    try:
        card = await _read_card(spec, headers)
    except Exception as problem:
        reason = f"A2A sub-agent {spec.name!r} could not be set up ({cause(problem)}): is {spec.url} an A2A agent that is running?"
        if spec.optional:
            logger.warning("%s It is optional, so it is left out.", reason)
            return None
        raise BundleError(reason) from None
    return _subagent(spec, card, headers)


async def build_a2a_subagents(specs: Sequence[A2aSubAgentSpec], env: Mapping[str, str] = os.environ) -> list[CompiledSubAgent]:
    """One sub-agent per spec, in the profile's order. An optional one that cannot be reached is left out with a warning."""
    built = [await _build_one(spec, env) for spec in specs]
    return [sub for sub in built if sub is not None]
