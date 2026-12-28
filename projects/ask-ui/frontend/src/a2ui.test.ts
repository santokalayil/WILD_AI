import {describe, expect, it} from 'vitest';

import {capabilitiesOf, createProcessor} from './a2ui';
import {ASK_CATALOG_ID, basicCatalog} from './catalog';

describe('capabilitiesOf', () => {
  it('lists the basic catalog and ours by id, in that order, and sends no inline catalogs', () => {
    const capabilities = capabilitiesOf(createProcessor(() => {}));
    expect(capabilities).toEqual({'1.0': {supportedCatalogIds: [basicCatalog.id, ASK_CATALOG_ID]}});
  });
});
