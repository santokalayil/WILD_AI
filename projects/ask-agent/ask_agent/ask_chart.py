"""The show_chart tool: draw numbers as a chart in the chat.

The model only says what to draw (type, title, which keys, the rows). This code writes the
A2UI message, checks that the chart can really be drawn, and gives every chart its own surface
id. The message goes to the page as an artifact of the tool result, not through the model, so
the numbers are not copied again as text.

The page's own catalog (see catalog.py) has the `Chart`; the Card around it is a basic component.
"""

from typing import Annotated, Any, Literal

from langchain_core.tools import tool
from pydantic import BaseModel, model_validator
from pydantic import Field as PydanticField

from ask_agent.progress import labeled
from ask_agent.catalog import custom, surface_message

Key = Annotated[str, PydanticField(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,39}$")]


class SeriesSpec(BaseModel):
    """One line, or one set of bars: which key of each row holds its value."""

    key: Key
    label: str | None = PydanticField(default=None, max_length=40, description="Name shown in the legend.")


class ChartArgs(BaseModel):
    title: str = PydanticField(min_length=1, max_length=80)
    chart_type: Literal["bar", "line", "pie"] = PydanticField(
        description="bar or line: compare values or show change over time. pie: shares of one total."
    )
    x_key: Key = PydanticField(description="The key of each row that names it, e.g. month.")
    series: list[SeriesSpec] = PydanticField(min_length=1, max_length=4)
    data: list[dict[str, str | int | float]] = PydanticField(
        min_length=1, max_length=100, description="One object per row, e.g. {'month': 'Jan', 'sales': 120}."
    )

    @model_validator(mode="after")
    def _can_be_drawn(self) -> "ChartArgs":
        keys = [s.key for s in self.series]
        if len(set(keys)) != len(keys):
            raise ValueError("each series needs a different key")
        if self.chart_type == "pie" and len(keys) != 1:
            raise ValueError("a pie chart shows exactly one series")
        for i, row in enumerate(self.data, start=1):
            if self.x_key not in row:
                raise ValueError(f"row {i} has no '{self.x_key}'")
            for key in keys:
                if key not in row:
                    raise ValueError(f"row {i} has no value for '{key}'")
                if isinstance(row[key], str):
                    raise ValueError(f"row {i}: '{key}' must be a number")
        return self


def build_chart(chart: ChartArgs) -> dict[str, Any]:
    """One `createSurface` message (A2UI v1.0) with a card around the chart."""
    return surface_message(
        "chart",
        [
            {"id": "root", "component": "Card", "child": "chart"},
            custom(
                {
                    "id": "chart",
                    "component": "Chart",
                    "title": chart.title,
                    "chartType": chart.chart_type,
                    "xKey": chart.x_key,
                    "series": [s.model_dump(exclude_none=True) for s in chart.series],
                    "data": chart.data,
                }
            ),
        ],
    )


@labeled("Drawing a chart", detail="title")
@tool(args_schema=ChartArgs, response_format="content_and_artifact")
def show_chart(title, chart_type, x_key, series, data):
    """Show numbers to the user as a chart (bar, line or pie). Never draw a chart as text instead.

    Use it when a picture helps: values compared, a change over time, or shares of a total.
    For real data, call it after you have the numbers from a tool, and never invent real numbers.
    If the user asks for an illustrative or made-up chart, you may use made-up values, and the
    title must say they are example data. The chart is drawn for the user, so reply with a short
    sentence about it and do not list the numbers again.
    """
    chart = ChartArgs(title=title, chart_type=chart_type, x_key=x_key, series=series, data=data)
    return "The chart is now shown to the user. Do not repeat its numbers.", {"a2ui": build_chart(chart)}
