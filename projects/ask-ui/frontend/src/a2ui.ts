// The A2UI view layer for the web: the official React renderer on top of web_core.
// Imports follow the installed @a2ui/react README: the processor from the web_core root,
// the v1.0 basic catalog from its own path.
import {MessageProcessor, type ActionPayload} from '@a2ui/web_core';
import {basicCatalog} from '@a2ui/web_core/catalogs/basic/v1';

export function createProcessor(onAction: (action: ActionPayload) => void) {
  return new MessageProcessor([basicCatalog], onAction);
}

export type Processor = ReturnType<typeof createProcessor>;
