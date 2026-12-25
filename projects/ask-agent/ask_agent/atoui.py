from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.schema import ProtocolVersion
from a2ui.inference_formats import ExpressFormatFactory
from a2ui.processor import A2uiGenerator, CatalogConfig
from a2ui.parser import A2uiPart
from a2ui.utils import RendererState

cat = BasicCatalog(ProtocolVersion.V1_0)
gen = A2uiGenerator(
    catalogs=[CatalogConfig(catalog=cat)],
    inference_format_factory=ExpressFormatFactory()
)
caps = {"1.0": {"supportedCatalogIds": [cat.catalog_id]}}
# a2ui_state = RendererState([cat])
# cat.catalog_id = 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json'
# proc = gen.create_processor(
#     renderer_capabilities=caps,
#     state=a2ui_state
# )

# from pathlib import Path
# Path(__file__).with_name("a2ui_prompt.md").write_text(proc.prompt_snippet, encoding="utf-8")
