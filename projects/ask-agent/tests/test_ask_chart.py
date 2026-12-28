import json

import pytest
from pydantic import ValidationError

from ask_agent.ask_chart import CHART_CATALOG_ID, ChartArgs, SeriesSpec, build_chart, show_chart
from ask_agent.tools import get_sales

ROWS = [{"month": "Jan", "sales": 120}, {"month": "Feb", "sales": 90.5}]


def args(**changes):
    base = dict(title="Sales by month", chart_type="bar", x_key="month", series=[SeriesSpec(key="sales", label="Sales")], data=ROWS)
    return ChartArgs(**{**base, **changes})


def components(message):
    return {c["id"]: c for c in message["createSurface"]["components"]}


def test_the_message_names_the_chart_catalog_and_has_a_card_around_the_chart():
    message = build_chart(args())
    assert message["version"] == "1.0"
    assert message["createSurface"]["catalogId"] == CHART_CATALOG_ID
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


def test_the_catalog_id_matches_the_one_the_page_knows():
    page = open("../ask-ui/frontend/src/catalog.ts").read()
    assert f"'{CHART_CATALOG_ID}'" in page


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
    assert result.artifact["a2ui"]["createSurface"]["catalogId"] == CHART_CATALOG_ID


def test_sales_come_back_as_rows_a_chart_can_use():
    rows = json.loads(get_sales.invoke({"customer_name": " sajan "}))
    assert rows[0].keys() == {"month", "sales"} and len(rows) >= 3


def test_sales_of_an_unknown_customer_say_so():
    assert "not found" in get_sales.invoke({"customer_name": "nobody"})
