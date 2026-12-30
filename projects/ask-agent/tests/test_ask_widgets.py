import json

import pytest
from a2ui.utils import RendererState
from pydantic import ValidationError

from ask_agent.ask_widgets import (
    ColumnSpec,
    StatSpec,
    StatsArgs,
    TableArgs,
    build_stats,
    build_table,
    show_stats,
    show_table,
)
from ask_agent.catalog import ASK_CATALOG, ASK_CATALOG_ID
from ask_agent.reply import CATALOG
from support import demo_tool

get_sales_summary = demo_tool("get_sales_summary")  # the sales tools live in the demo bundle
list_customers = demo_tool("list_customers")

ROWS = [
    {"name": "Sajan", "role": "Sales executive", "age": 41},
    {"name": "kunjumon", "role": "Farmer", "age": 58},
]


def table(**changes):
    base = dict(
        title="Customers",
        columns=[ColumnSpec(key="name", label="Name"), ColumnSpec(key="role")],
        rows=ROWS,
    )
    return TableArgs(**{**base, **changes})


def stats(**changes):
    base = dict(
        title="Sajan",
        stats=[StatSpec(label="Total sales", value=850, note="Jan to Jun"), StatSpec(label="Best month", value="Jun")],
    )
    return StatsArgs(**{**base, **changes})


def parts(message):
    return {c["id"]: c for c in message["createSurface"]["components"]}


def test_the_catalog_id_matches_the_one_the_page_knows():
    page = open("../ask-ui/frontend/src/catalog.ts").read()
    assert f"'{ASK_CATALOG_ID}'" in page


# ---- table


def test_a_table_message_defaults_to_the_basic_catalog_and_tags_the_table_with_ours():
    message = build_table(table())
    assert message["version"] == "1.0"
    assert message["createSurface"]["catalogId"] == CATALOG.catalog_id
    assert parts(message)["table"]["@catalogId"] == ASK_CATALOG_ID
    RendererState([CATALOG, ASK_CATALOG]).apply([message])
    p = parts(message)
    assert p["root"]["component"] == "Card" and p["root"]["child"] == "table"
    t = p["table"]
    assert t["component"] == "Table" and t["title"] == "Customers"
    assert t["columns"] == [{"key": "name", "label": "Name"}, {"key": "role"}]
    assert t["rows"] == ROWS


def test_every_table_gets_its_own_surface_id():
    ids = {build_table(table())["createSurface"]["surfaceId"] for _ in range(3)}
    assert len(ids) == 3 and all(i.startswith("table-") for i in ids)


@pytest.mark.parametrize(
    "changes",
    [
        dict(columns=[]),
        dict(rows=[]),
        dict(columns=[ColumnSpec(key="name"), ColumnSpec(key="name")]),  # the same column twice
        dict(rows=[{"name": "Sajan"}]),  # the role value is missing
        dict(columns=[ColumnSpec(key=f"c{i}") for i in range(9)], rows=[{f"c{i}": 1 for i in range(9)}]),  # too wide
    ],
)
def test_a_table_that_cannot_be_drawn_is_refused(changes):
    with pytest.raises(ValidationError):
        table(**changes)


def test_the_table_tool_tells_the_model_it_was_shown_and_hands_the_message_on():
    result = show_table.invoke({"name": "show_table", "args": table().model_dump(), "id": "t1", "type": "tool_call"})
    assert result.content == "The table is now shown to the user. Do not repeat its rows."
    assert result.artifact["a2ui"]["createSurface"]["catalogId"] == CATALOG.catalog_id


# ---- stats


def test_a_stats_message_puts_one_stat_per_item_in_a_row_inside_a_card():
    message = build_stats(stats())
    assert message["createSurface"]["catalogId"] == CATALOG.catalog_id
    assert all(parts(message)[i]["@catalogId"] == ASK_CATALOG_ID for i in ("stat_1", "stat_2"))
    assert "@catalogId" not in parts(message)["row"]
    RendererState([CATALOG, ASK_CATALOG]).apply([message])
    p = parts(message)
    assert p["root"]["component"] == "Card" and p["root"]["child"] == "row"
    assert p["row"]["component"] == "Row" and p["row"]["children"] == ["stat_1", "stat_2"]
    tag = {"@catalogId": ASK_CATALOG_ID}
    assert p["stat_1"] == {"id": "stat_1", "component": "Stat", "label": "Total sales", "value": 850, "note": "Jan to Jun", **tag}
    assert p["stat_2"] == {"id": "stat_2", "component": "Stat", "label": "Best month", "value": "Jun", **tag}


def test_every_stats_card_gets_its_own_surface_id():
    ids = {build_stats(stats())["createSurface"]["surfaceId"] for _ in range(3)}
    assert len(ids) == 3 and all(i.startswith("stats-") for i in ids)


@pytest.mark.parametrize(
    "changes",
    [
        dict(stats=[]),
        dict(stats=[StatSpec(label="x", value=1)] * 7),  # more than six do not fit in a row
        dict(stats=[{"label": "", "value": 1}]),  # a card with no label
    ],
)
def test_stats_that_cannot_be_drawn_are_refused(changes):
    with pytest.raises(ValidationError):
        stats(**changes)


def test_the_stats_tool_tells_the_model_it_was_shown_and_hands_the_message_on():
    result = show_stats.invoke({"name": "show_stats", "args": stats().model_dump(), "id": "s1", "type": "tool_call"})
    assert result.content == "The numbers are now shown to the user. Do not repeat them."
    assert result.artifact["a2ui"]["createSurface"]["catalogId"] == CATALOG.catalog_id


# ---- fixture data the new tools can show


def test_customers_come_back_as_rows_a_table_can_use():
    rows = json.loads(list_customers.invoke({}))
    assert len(rows) >= 2 and {"name", "role", "place"} <= rows[0].keys()
    assert {r["name"] for r in rows} >= {"Sajan", "kunjumon"}


def test_the_sales_summary_comes_back_as_label_and_value_pairs():
    rows = json.loads(get_sales_summary.invoke({"customer_name": " sajan "}))
    by_label = {r["label"]: r["value"] for r in rows}
    assert by_label["Total sales"] == 850 and by_label["Best month"] == "Jun"
    assert "Average per month" in by_label


def test_the_sales_summary_of_an_unknown_customer_says_so():
    assert "not found" in get_sales_summary.invoke({"customer_name": "nobody"})
