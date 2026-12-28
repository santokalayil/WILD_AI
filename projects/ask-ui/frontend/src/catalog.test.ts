/// <reference types="node" />
// The page's own catalog holds only the components this page adds. The agent keeps the same
// catalog as a file (ask-agent/ask_agent/ask_catalog.json) and loads it with Catalog.from_json, as the
// A2UI guide "How to Define a Catalog" describes. The page's export is the source: this test fails
// when the two drift. To rewrite the agent's file after a change here, run the tests with the
// variable UPDATE_ASK_CATALOG set to 1 (./commands.sh catalog does this).
import {readFileSync, writeFileSync} from 'node:fs';
import {MessageProcessor} from '@a2ui/web_core';
import {describe, expect, it} from 'vitest';

import {ASK_CATALOG_ID, askCatalog, basicCatalog} from './catalog';

const {env} = process;
const AGENT_FILE = new URL('../../../ask-agent/ask_agent/ask_catalog.json', import.meta.url);

type Exported = {catalogId: string; components: Record<string, unknown>; functions?: Record<string, unknown>};

function exported(): Exported {
  const processor = new MessageProcessor([basicCatalog, askCatalog]);
  const capabilities = processor.getRendererCapabilities({versions: ['1.0'], includeInlineCatalogs: true}) as {
    '1.0': {inlineCatalogs: Exported[]};
  };
  const found = capabilities['1.0'].inlineCatalogs.find((c) => c.catalogId === ASK_CATALOG_ID);
  if (!found) throw new Error('the ask catalog was not exported');
  return found;
}

describe('ask catalog', () => {
  it('holds only the four components this page adds', () => {
    expect([...askCatalog.components.keys()].sort()).toEqual(['Chart', 'Select', 'Stat', 'Table']);
  });

  it('has no functions, so nothing needs allowedCallers', () => {
    expect(Object.keys(exported().functions ?? {})).toEqual([]);
  });

  it('is the catalog file the agent holds', () => {
    if (env.UPDATE_ASK_CATALOG) writeFileSync(AGENT_FILE, JSON.stringify(exported(), null, 2) + '\n');
    expect(JSON.parse(readFileSync(AGENT_FILE, 'utf8'))).toEqual(JSON.parse(JSON.stringify(exported())));
  });

  it('is advertised next to the basic catalog by id', () => {
    const processor = new MessageProcessor([basicCatalog, askCatalog]);
    const caps = processor.getRendererCapabilities({versions: ['1.0']}) as {'1.0': {supportedCatalogIds: string[]}};
    expect(caps['1.0'].supportedCatalogIds).toEqual([basicCatalog.id, ASK_CATALOG_ID]);
  });
});
