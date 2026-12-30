import json

from pydantic import BaseModel, Field
from langchain.tools import tool, ToolRuntime
from ask_agent.progress import labeled, report_progress
from ask_agent.context import SanContext


@labeled("Checking my name")
@tool(
        description="Agent name need to be return from here, if use asks what is your name, then call this tool and the reply",
        return_direct=False,
    )
def agent_name(runtime: ToolRuntime[SanContext]) -> str:
    return "Agent Name is SanAI, developed by SanCorporation"


@labeled("Checking your name")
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


@labeled("Looking up the customer", detail="customer_name")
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


SALES = {
    "Sajan": [("Jan", 120), ("Feb", 90), ("Mar", 150), ("Apr", 170), ("May", 130), ("Jun", 190)],
    "kunjumon": [("Jan", 40), ("Feb", 55), ("Mar", 35), ("Apr", 70), ("May", 80), ("Jun", 65)],
}


@labeled("Reading the sales figures", detail="customer_name")
@tool(
    description=(
        "Returns one customer's monthly sales as JSON rows like {\"month\": \"Jan\", \"sales\": 120}. "
        "Use it when the user asks about a customer's sales. The rows can be drawn with show_chart."
    ),
    args_schema=CustomerArgs,
    return_direct=False,
)
def get_sales(customer_name: str) -> str:
    found = {name.casefold(): rows for name, rows in SALES.items()}
    key = customer_name.strip().casefold()
    if key not in found:
        return "Customer name not found. please provide the valid customer name"
    # These demo tools answer in about a millisecond, so this line flashes by; it is here so the whole path (a tool
    # reporting, the stream, the page) is exercised by the real agent. A slow tool (a database, an API) is the use.
    report_progress(f"Found {len(found[key])} months of sales for {customer_name.strip()}")
    return json.dumps([{"month": month, "sales": sales} for month, sales in found[key]])


CUSTOMERS = [
    {"name": "Sajan", "role": "Sales executive", "place": "Pathanamathitta"},
    {"name": "kunjumon", "role": "Farmer", "place": "Malayalappuzha"},
]


@labeled("Listing the customers")
@tool(
    description=(
        "Returns every customer as JSON rows like {\"name\": \"Sajan\", \"role\": \"Sales executive\", "
        "\"place\": \"Pathanamathitta\"}. Use it when the user asks who the customers are. "
        "The rows can be shown with show_table."
    ),
    return_direct=False,
)
def list_customers() -> str:
    report_progress(f"Found {len(CUSTOMERS)} customers")
    return json.dumps(CUSTOMERS)


@labeled("Adding up the sales", detail="customer_name")
@tool(
    description=(
        "Returns one customer's sales summary as JSON rows like {\"label\": \"Total sales\", \"value\": 850}. "
        "Use it when the user wants headline numbers (total, best month, average). "
        "The rows can be shown with show_stats."
    ),
    args_schema=CustomerArgs,
    return_direct=False,
)
def get_sales_summary(customer_name: str) -> str:
    found = {name.casefold(): rows for name, rows in SALES.items()}
    key = customer_name.strip().casefold()
    if key not in found:
        return "Customer name not found. please provide the valid customer name"
    rows = found[key]
    report_progress(f"Adding up {len(rows)} months of sales")
    total = sum(sales for _, sales in rows)
    best_month, _ = max(rows, key=lambda r: r[1])
    return json.dumps(
        [
            {"label": "Total sales", "value": total},
            {"label": "Best month", "value": best_month},
            {"label": "Average per month", "value": round(total / len(rows), 1)},
        ]
    )


TOOLS = [agent_name, user_name, get_customer_details, get_sales, get_sales_summary, list_customers]
