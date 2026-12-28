"""The page's catalog and the one shape every widget tool sends: a Card around its parts.

The catalog id names the page's catalog: the basic A2UI components plus the ones ask-ui adds
(Chart, Table, Stat). The page (ask-ui, `src/catalog.ts`) writes the same id; a test compares them.
"""

import uuid
from typing import Any

ASK_CATALOG_ID = "https://ask.local/catalogs/ask/v1.json"


def surface_message(prefix: str, components: list[dict[str, Any]]) -> dict[str, Any]:
    """One `createSurface` message (A2UI v1.0). Every call gets a new surface id, so a second
    widget never collides with the first (see wiki: a surface id can only be created once)."""
    return {
        "version": "1.0",
        "createSurface": {
            "surfaceId": f"{prefix}-{uuid.uuid4().hex[:8]}",
            "catalogId": ASK_CATALOG_ID,
            "components": components,
        },
    }
