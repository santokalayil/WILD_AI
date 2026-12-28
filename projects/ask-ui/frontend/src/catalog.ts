// The catalogs the page can draw: the basic one, and the same one plus the components this
// page adds (Chart, Table, Stat, Select). The agent names the second one in `createSurface` when it
// wants to show one of them; its id is also written in the agent's own code
// (ask_agent/catalog.py), so the two must stay the same (a test compares them).
import {basicCatalog} from '@a2ui/web_core/catalogs/basic/v1';

import {Chart} from './Chart';
import {Select} from './Select';
import {Stat} from './Stat';
import {Table} from './Table';

export const ASK_CATALOG_ID = 'https://ask.local/catalogs/ask/v1.json';

export const appCatalog = basicCatalog.copyWith({
  catalogId: ASK_CATALOG_ID,
  components: [...basicCatalog.components.values(), Chart, Table, Stat, Select] as never,
});

export {basicCatalog};
