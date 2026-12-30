from pydantic import BaseModel
from langchain_litellm import ChatLiteLLM

from ask_agent.bundle.profile import ReasoningSpec


class SanChatLiteLLM(ChatLiteLLM):
    """ChatLiteLLM keeps LiteLLM's own usage object in each reply. LangChain's
    tracer cannot convert it cleanly and prints serializer warnings on every call.
    Store the token counts as a plain dict instead."""

    def _create_chat_result(self, response, **params):
        result = super()._create_chat_result(response, **params)
        if result.llm_output is None:
            print("WARNING: llm_output is None")
            # result.llm_output = {}
            raise ValueError("llm_output is None")
        usage = result.llm_output.get("token_usage")
        if isinstance(usage, BaseModel):
            result.llm_output["token_usage"] = usage.model_dump()
        return result


def build_model(name: str, reasoning: ReasoningSpec | None = None) -> SanChatLiteLLM:
    """The chat model for a bundle's `model` setting, for example "azure/gpt-6-luna". Keys come from the environment.

    `reasoning` is the bundle's `[reasoning]` table. A summary is only returned when it is asked for with the dict
    form `{"effort": ..., "summary": ...}`; the plain effort string (what `summary = "off"` sends) returns none."""
    if reasoning is None:
        return SanChatLiteLLM(model=name)
    if reasoning.summary == "off":
        return SanChatLiteLLM(model=name, model_kwargs={"reasoning_effort": reasoning.effort})
    effort = {"effort": reasoning.effort, "summary": reasoning.summary}
    return SanChatLiteLLM(model=name, model_kwargs={"reasoning_effort": effort})
