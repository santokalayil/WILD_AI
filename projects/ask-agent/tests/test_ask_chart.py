import json

import pytest
from a2ui.utils import RendererState
from pydantic import ValidationError

from ask_agent.ask_chart import ChartArgs, SeriesSpec, build_chart, show_chart
from ask_agent.catalog import ASK_CATALOG, ASK_CATALOG_ID
from ask_agent.reply import CATALOG
from support import demo_tool

get_sales = demo_tool("get_sales")  # the sales tools live in the demo bundle

ROWS = [{"month": "Jan", "sales": 120}, {"month": "Feb", "sales": 90.5}]


def args(**changes):
    base = dict(title="Sales by month", chart_type="bar", x_key="month", series=[SeriesSpec(key="sales", label="Sales")], data=ROWS)
    return ChartArgs(**{**base, **changes})


def components(message):
    return {c["id"]: c for c in message["createSurface"]["components"]}


def test_the_message_defaults_to_the_basic_catalog_and_tags_the_chart_with_ours():
    message = build_chart(args())
    assert message["version"] == "1.0"
    assert message["createSurface"]["catalogId"] == CATALOG.catalog_id
    assert components(message)["chart"]["@catalogId"] == ASK_CATALOG_ID
    RendererState([CATALOG, ASK_CATALOG]).apply([message])
    parts = components(message)
    assert parts["root"]["component"] == "Card" and parts["root"]["child"] == "chart"
    chart = parts["chart"]
    assert chart["component"] == "Chart" and chart["chartType"] == "bar" and chart["xKey"] == "month"
    assert chart["title"] == "Sales by month"
    assert chart["series"] == [{"key": "sales", "label": "Sales"}]
    assert chart["data"] == ROWS


def test_every_chart_gets_its_own_surface_id():
    ids = {build_chart(args())["createSurface"]["surfaceId"] for _ in range(3)}
    assert len(ids) == 3 and all(i.startswith("chart-") for i in ids)


@pytest.mark.parametrize(
    "changes",
    [
        dict(chart_type="radar"),
        dict(data=[]),
        dict(series=[]),
        dict(data=[{"sales": 1}]),  # the x key is missing
        dict(data=[{"month": "Jan"}]),  # the series value is missing
        dict(data=[{"month": "Jan", "sales": "lots"}]),  # not a number
        dict(series=[SeriesSpec(key="sales"), SeriesSpec(key="sales")]),  # the same series twice
        dict(chart_type="pie", series=[SeriesSpec(key="sales"), SeriesSpec(key="other")]),  # pie shows one series
    ],
)
def test_a_chart_that_cannot_be_drawn_is_refused(changes):
    with pytest.raises(ValidationError):
        args(**changes)


def test_the_tool_tells_the_model_it_was_shown_and_hands_the_message_on():
    result = show_chart.invoke(
        {"name": "show_chart", "args": args().model_dump(), "id": "c1", "type": "tool_call"}
    )
    assert result.content == "The chart is now shown to the user. Do not repeat its numbers."
    assert result.artifact["a2ui"]["createSurface"]["catalogId"] == CATALOG.catalog_id


def test_sales_come_back_as_rows_a_chart_can_use():
    rows = json.loads(get_sales.invoke({"customer_name": " sajan "}))
    assert rows[0].keys() == {"month", "sales"} and len(rows) >= 3


def test_sales_of_an_unknown_customer_say_so():
    assert "not found" in get_sales.invoke({"customer_name": "nobody"})
