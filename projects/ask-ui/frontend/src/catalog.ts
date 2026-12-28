// The catalogs the page can draw: the basic one, and the same one plus a Chart. The agent
// names the second one in `createSurface` when it wants to show a chart; its id is also
// written in the agent's own code (ask_chart.py), so the two must stay the same.
import {basicCatalog} from '@a2ui/web_core/catalogs/basic/v1';

import {Chart} from './Chart';

export const CHART_CATALOG_ID = 'https://ask.local/catalogs/basic-chart/v1.json';

export const appCatalog = basicCatalog.copyWith({
  catalogId: CHART_CATALOG_ID,
  components: [...basicCatalog.components.values(), Chart] as never,
});

export {basicCatalog};
