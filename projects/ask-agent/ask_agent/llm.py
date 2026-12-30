from pydantic import BaseModel
from langchain_litellm import ChatLiteLLM


DEPLOYMENT = "gpt-6-luna"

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


def build_model(name: str) -> SanChatLiteLLM:
    """The chat model for a bundle's `model` setting, for example "azure/gpt-6-luna". Keys come from the environment."""
    return SanChatLiteLLM(model=name)
