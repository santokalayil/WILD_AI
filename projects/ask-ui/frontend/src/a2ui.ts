// The A2UI view layer for the web: the official React renderer on top of web_core.
// Imports follow the installed @a2ui/react README: the processor from the web_core root.
// Two catalogs are known: the basic one (forms and text) and the same plus Chart, Table and Stat.
import {MessageProcessor, type ActionPayload} from '@a2ui/web_core';
import {appCatalog, basicCatalog} from './catalog';

export function createProcessor(onAction: (action: ActionPayload) => void) {
  return new MessageProcessor([basicCatalog, appCatalog], onAction);
}

export type Processor = ReturnType<typeof createProcessor>;
