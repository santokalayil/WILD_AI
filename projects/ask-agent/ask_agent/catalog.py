"""The page's own catalog, and the one shape every widget tool sends: a Card around its parts.

ask-ui adds a few components to the basic A2UI ones (Chart, Table, Stat, Select) in a catalog of
its own that holds only those four, as the A2UI guide "How to Define a Catalog" describes. The agent
keeps that catalog as a file, `ask_catalog.json`, and loads it with `Catalog.from_json`. The file is
written by the page's tests from the page's own export (ask-ui, `src/catalog.test.ts`), so the two
cannot drift.

A surface names the basic catalog as its default, and each of our components carries `@catalogId`
(use `custom`). That keeps the basic components out of our catalog and out of the agent's prompt.
"""

import json
import uuid
from pathlib import Path
from typing import Any

from a2ui.core import Catalog

from ask_agent.reply import CATALOG

ASK_CATALOG = Catalog.from_json(
    json.loads(Path(__file__).with_name("ask_catalog.json").read_text(encoding="utf-8"))
)
ASK_CATALOG_ID = ASK_CATALOG.catalog_id


def custom(component: dict[str, Any]) -> dict[str, Any]:
    """Mark a component as one of ours, so the page looks it up in our catalog."""
    return {**component, "@catalogId": ASK_CATALOG_ID}


def surface_message(prefix: str, components: list[dict[str, Any]]) -> dict[str, Any]:
    """One `createSurface` message (A2UI v1.0). Every call gets a new surface id, so a second
    widget never collides with the first (see wiki: a surface id can only be created once)."""
    return {
        "version": "1.0",
        "createSurface": {
            "surfaceId": f"{prefix}-{uuid.uuid4().hex[:8]}",
            "catalogId": CATALOG.catalog_id,
            "components": components,
        },
    }
