"""Turn a model reply written in A2UI Express into chat text and A2UI wire messages."""

from typing import Any

from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.schema import ProtocolVersion
from a2ui.inference_formats import ExpressFormatFactory
from a2ui.parser import A2uiPart
from a2ui.processor import A2uiGenerator, CatalogConfig

from ask_ui.port import A2uiEvent, Event, TextEvent

CATALOG = BasicCatalog(ProtocolVersion.V1_0)
CAPABILITIES = {"1.0": {"supportedCatalogIds": [CATALOG.catalog_id]}}
_GENERATOR = A2uiGenerator(
    catalogs=[CatalogConfig(catalog=CATALOG)],
    inference_format_factory=ExpressFormatFactory(),
)


def prompt_snippet() -> str:
    """The A2UI instructions to append to the agent's system prompt."""
    return _GENERATOR.create_processor(CAPABILITIES).prompt_snippet


def as_dict(message: Any) -> dict[str, Any]:
    if isinstance(message, dict):
        return message
    return message.model_dump(by_alias=True, exclude_none=True)


def split_reply(text: str) -> list[Event]:
    """Split a reply into text and wire messages, in order.

    Each reply is checked on its own (a chat agent keeps no surface state between turns,
    as the A2UI agent guide advises), so a repeated surface id is fine. A reply that
    breaks the rules, such as `update=true` on a surface it never created, raises
    `a2ui.core.A2uiError`; the caller decides whether to retry.
    """
    stream = _GENERATOR.create_processor(CAPABILITIES).open_stream()
    events: list[Event] = []
    for part in [*stream.feed(text), *stream.close()]:
        if isinstance(part, A2uiPart):
            events.extend(A2uiEvent(as_dict(m)) for m in part.a2ui)
        elif part.text.strip():
            events.append(TextEvent(part.text.strip()))
    return events
