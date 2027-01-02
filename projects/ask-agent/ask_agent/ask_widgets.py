"""The show_table and show_stats tools: a table, or a row of number cards, in the chat.

Like show_chart, the model only says what to show. This code checks it can be drawn, writes the
A2UI message and hands it to the page as the tool result's artifact, so the rows and numbers
are not copied again as text.
"""

from typing import Annotated, Any

from langchain_core.tools import tool
from pydantic import BaseModel, model_validator
from pydantic import Field as PydanticField

from ask_agent.progress import labeled
from ask_agent.catalog import custom, surface_message

Key = Annotated[str, PydanticField(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,39}$")]
Cell = str | int | float


class ColumnSpec(BaseModel):
    """One column: which key of each row it shows."""

    key: Key
    label: str | None = PydanticField(default=None, max_length=40, description="Heading. The key is used if empty.")


class TableArgs(BaseModel):
    title: str = PydanticField(min_length=1, max_length=80)
    columns: list[ColumnSpec] = PydanticField(min_length=1, max_length=8)
    rows: list[dict[str, Cell]] = PydanticField(
        min_length=1, max_length=200, description="One object per row, e.g. {'name': 'Sajan', 'role': 'Sales'}."
    )

    @model_validator(mode="after")
    def _can_be_drawn(self) -> "TableArgs":
        keys = [c.key for c in self.columns]
        if len(set(keys)) != len(keys):
            raise ValueError("each column needs a different key")
        for i, row in enumerate(self.rows, start=1):
            for key in keys:
                if key not in row:
                    raise ValueError(f"row {i} has no value for '{key}'")
        return self


def build_table(table: TableArgs) -> dict[str, Any]:
    return surface_message(
        "table",
        [
            {"id": "root", "component": "Card", "child": "table"},
            custom(
                {
                    "id": "table",
                    "component": "Table",
                    "title": table.title,
                    "columns": [c.model_dump(exclude_none=True) for c in table.columns],
                    "rows": table.rows,
                }
            ),
        ],
    )


@labeled("Building a table", detail="title")
@tool(args_schema=TableArgs, response_format="content_and_artifact")
def show_table(title, columns, rows):
    """Show rows of data to the user as a table, after you have the data from a tool.

    Use it for a list of things with several facts each (customers, orders). The rows may be
    worked out from what a tool returned (percentages, totals), but never invent rows. The table
    is drawn for the user, so reply with a short sentence about it and do not list the rows again.
    """
    table = TableArgs(title=title, columns=columns, rows=rows)
    return "The table is now shown to the user. Do not repeat its rows.", {"a2ui": build_table(table)}


class StatSpec(BaseModel):
    """One number card: a label, a value and an optional small note under it."""

    label: str = PydanticField(min_length=1, max_length=40)
    value: Cell
    note: str | None = PydanticField(default=None, max_length=60, description="e.g. 'Jan to Jun'.")


class StatsArgs(BaseModel):
    title: str = PydanticField(min_length=1, max_length=80)
    stats: list[StatSpec] = PydanticField(min_length=1, max_length=6)


def build_stats(stats: StatsArgs) -> dict[str, Any]:
    ids = [f"stat_{i}" for i in range(1, len(stats.stats) + 1)]
    return surface_message(
        "stats",
        [
            {"id": "root", "component": "Card", "child": "row"},
            {"id": "row", "component": "Row", "children": ids},
            *[
                custom({"id": id_, "component": "Stat", **s.model_dump(exclude_none=True)})
                for id_, s in zip(ids, stats.stats)
            ],
        ],
    )


@labeled("Working out the figures", detail="title")
@tool(args_schema=StatsArgs, response_format="content_and_artifact")
def show_stats(title, stats):
    """Show a few key numbers to the user as cards (a label, a big value, a small note).

    Use it for headline numbers like a total, a best month or an average. For real data, call it
    after you have the numbers from a tool, and never invent real numbers. If the user asks for
    illustrative cards, you may use made-up values, and the title must say they are example data.
    The cards are drawn for the user, so reply with a short sentence and do not list the numbers again.
    """
    cards = StatsArgs(title=title, stats=stats)
    return "The numbers are now shown to the user. Do not repeat them.", {"a2ui": build_stats(cards)}
