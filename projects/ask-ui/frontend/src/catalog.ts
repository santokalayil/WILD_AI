// The catalogs the page can draw: the basic one, and a small one of its own with only the components
// this page adds (Chart, Table, Stat, Select). The two sit side by side. A surface names the basic
// catalog as its default, and each of our components carries `@catalogId` with the id below, as the
// A2UI guide "How to Define a Catalog" describes. The agent holds the same small catalog as a file
// (ask-agent/ask_agent/ask_catalog.json) and writes the same id (ask_agent/catalog.py); tests compare
// both. It repeats none of the basic components, so the agent's prompt does not carry them twice.
import type {ReactCatalogComponent} from '@a2ui/react';
import {Catalog} from '@a2ui/web_core';
import {basicCatalog} from '@a2ui/web_core/catalogs/basic/v1';

import {Chart} from './Chart';
import {Select} from './Select';
import {Stat} from './Stat';
import {Table} from './Table';

export const ASK_CATALOG_ID = 'https://ask.local/catalogs/ask/v1.json';

export const askCatalog = new Catalog<ReactCatalogComponent>(ASK_CATALOG_ID, '1.0', [Chart, Table, Stat, Select], []);

export {basicCatalog};
