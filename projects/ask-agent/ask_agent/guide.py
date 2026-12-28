"""The A2UI writing guide the model gets only when it may write UI itself.

Forms, charts, tables and number cards are drawn by code, so by default the model needs no guide.
The guide is about 4,500 tokens, most of the prompt, and every model call re-reads it.
"""

from functools import lru_cache

from a2ui.catalog_transformers.pruning import ComponentPruningTransformer, FunctionPruningTransformer
from a2ui.inference_formats import ExpressFormatFactory
from a2ui.processor import A2uiGenerator, CatalogConfig

from ask_agent import atoui
from ask_agent.widgets import WidgetConfig

FULL = atoui.gen.create_processor(atoui.caps).prompt_snippet


@lru_cache
def _lean(components: tuple[str, ...], functions: tuple[str, ...]) -> str:
    """The same guide for the same catalog id, but listing only these components and functions."""
    config = CatalogConfig(
        catalog=atoui.cat,
        transformers=[ComponentPruningTransformer(components), FunctionPruningTransformer(functions)],
    )
    generator = A2uiGenerator(catalogs=[config], inference_format_factory=ExpressFormatFactory())
    return generator.create_processor(atoui.caps).prompt_snippet


def a2ui_guide(config: WidgetConfig) -> str:
    """"" when the model may not write UI, the whole guide, or the guide cut down to the configured parts."""
    if config.a2ui_prompt == "off":
        return ""
    if config.a2ui_prompt == "full":
        return FULL
    return _lean(tuple(config.a2ui_components), tuple(config.a2ui_functions))
