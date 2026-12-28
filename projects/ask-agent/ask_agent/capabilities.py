"""What the client says it can draw, read from the A2UI renderer capabilities of one turn.

The page sends `{"1.0": {"supportedCatalogIds": [...]}}` with every turn (the spec scopes the
capabilities of a message to that turn). The shape is checked with the SDK's own model, so a
malformed value is rejected rather than half read.
"""

from typing import Any

from a2ui.core.schema.v1_0 import A2uiRendererCapabilities

from ask_agent.catalog import ASK_CATALOG_ID
from ask_agent.reply import CATALOG

_NAMES = {CATALOG.catalog_id: "basic", ASK_CATALOG_ID: "ask"}


def supported_catalog_ids(renderer_capabilities: dict[str, Any] | None) -> list[str] | None:
    """The catalog ids the client lists, in its order of preference.

    `None` when the client sent no capabilities at all, and `[]` when it sent some without a
    `1.0` entry. The two differ: the first says nothing, the second says no A2UI 1.0."""
    if renderer_capabilities is None:
        return None
    parsed = A2uiRendererCapabilities.model_validate(renderer_capabilities)
    return list(parsed.v1_0.supported_catalog_ids) if parsed.v1_0 else []


def catalog_names(ids: list[str]) -> list[str]:
    """Short names for the catalogs we know (`basic`, `ask`); any other id is kept as it is."""
    return [_NAMES.get(i, i) for i in ids]
