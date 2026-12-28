// The A2UI view layer for the web: the official React renderer on top of web_core.
// Imports follow the installed @a2ui/react README: the processor from the web_core root.
// Two catalogs are known: the basic one (forms and text) and our own small one (Chart, Table, Stat, Select).
import {MessageProcessor, type ActionPayload} from '@a2ui/web_core';
import {askCatalog, basicCatalog} from './catalog';

export function createProcessor(onAction: (action: ActionPayload) => void) {
  return new MessageProcessor([basicCatalog, askCatalog], onAction);
}

export type Processor = ReturnType<typeof createProcessor>;

/**
 * What this page can draw, to send with every message: the catalogs it holds, by id. Inline catalogs
 * stay off, as the A2UI client guide advises for production when the agent holds the matching schemas
 * (ours is the file ask-agent/ask_agent/ask_catalog.json).
 */
export function capabilitiesOf(processor: Processor) {
  return processor.getRendererCapabilities({versions: ['1.0']});
}
