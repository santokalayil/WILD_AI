from pydantic import BaseModel, Field
from langchain.tools import tool, ToolRuntime
from ask_agent.context import SanContext


@tool(
        description="Agent name need to be return from here, if use asks what is your name, then call this tool and the reply",
        return_direct=False,
    )
def agent_name(runtime: ToolRuntime[SanContext]) -> str:
    return "Agent Name is SanAI, developed by SanCorporation"


@tool(
        description="if uses asks to tell his/her name, then call this tool and the reply",
        return_direct=False,
    )
def user_name(runtime: ToolRuntime[SanContext]) -> str:
    return runtime.context.user_name


class CustomerArgs(BaseModel):
    customer_name: str = Field(
        description=(
            "The name of the customer the user is asking about, as identified in the "
            "conversation. If you are not sure which customer is meant, ask instead of guessing."
        )
    )

tool_description = (
    "Looks up one customer's profile by exact customer name. Use it when the user "
    "asks about a specific customer. Do not use it just because the user asks about "
    "themselves. If the customer is not clearly identified in the conversation, "
    "ask the user which customer they mean before calling."
)


@tool(
        description=tool_description,
        args_schema=CustomerArgs,
        return_direct=False,
)
def get_customer_details(customer_name: str) -> str:
    mapper = {
        "Sajan": "Sajan is from Pathanamathitta and he is a sales executive",
        "kunjumon": "Kunjumon is a farmer from Malayalappuzha",
    }
    # Names are matched ignoring case and surrounding spaces, so "Sajan" and "sajan" are the same customer.
    found = {name.casefold(): details for name, details in mapper.items()}
    key = customer_name.strip().casefold()
    if key not in found:
        return "Customer name not found. please provide the valid customer name"
    return found[key]
