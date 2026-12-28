import {MessageProcessor} from '@a2ui/web_core';
import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {StatView} from './StatView';
import {TableView} from './TableView';
import {askCatalog, ASK_CATALOG_ID, basicCatalog} from './catalog';

const surface = (components: object[], surfaceId = 's-1') => ({
  version: '1.0' as const,
  createSurface: {surfaceId, catalogId: basicCatalog.id, components},
});

async function process(message: object) {
  const processor = new MessageProcessor([basicCatalog, askCatalog]);
  await processor.processMessagesAsync([message] as never);
  return processor;
}

const tableComponents = (extra: Record<string, unknown> = {}) => [
  {id: 'root', component: 'Card', child: 'table'},
  {
    id: 'table',
    '@catalogId': ASK_CATALOG_ID,
    component: 'Table',
    title: 'Customers',
    columns: [{key: 'name', label: 'Name'}, {key: 'role'}],
    rows: [
      {name: 'Sajan', role: 'Sales executive'},
      {name: 'kunjumon', role: 'Farmer'},
    ],
    ...extra,
  },
];

const statsComponents = (extra: Record<string, unknown> = {}) => [
  {id: 'root', component: 'Card', child: 'row'},
  {id: 'row', component: 'Row', children: ['stat_1', 'stat_2']},
  {id: 'stat_1', '@catalogId': ASK_CATALOG_ID, component: 'Stat', label: 'Total sales', value: 850, note: 'Jan to Jun', ...extra},
  {id: 'stat_2', '@catalogId': ASK_CATALOG_ID, component: 'Stat', label: 'Best month', value: 'Jun'},
];

describe('page catalog', () => {
  it('has Table and Stat next to Chart, and none of the basic components', () => {
    for (const name of ['Table', 'Stat', 'Chart']) expect(askCatalog.components.has(name)).toBe(true);
    for (const name of ['Card', 'Row']) expect(askCatalog.components.has(name)).toBe(false);
    expect(askCatalog.id).toBe(ASK_CATALOG_ID);
  });

  it('accepts a table message and keeps the surface', async () => {
    const processor = await process(surface(tableComponents()));
    expect(processor.model.surfacesMap.has('s-1')).toBe(true);
  });

  it('accepts a row of stats and keeps the surface', async () => {
    const processor = await process(surface(statsComponents()));
    expect(processor.model.surfacesMap.has('s-1')).toBe(true);
  });

  it('rejects a table with no columns', async () => {
    await expect(process(surface(tableComponents({columns: []})))).rejects.toThrow();
  });

  it('rejects a stat with no label', async () => {
    await expect(process(surface(statsComponents({label: undefined})))).rejects.toThrow();
  });
});

describe('TableView', () => {
  const props = {
    title: 'Customers',
    columns: [{key: 'name', label: 'Name'}, {key: 'role'}],
    rows: [
      {name: 'Sajan', role: 'Sales executive'},
      {name: 'kunjumon', role: 'Farmer'},
    ],
  };

  it('shows the title, the headings and every row', () => {
    const out = renderToStaticMarkup(<TableView {...props} />);
    expect(out).toContain('Customers');
    expect(out).toContain('<th scope="col">Name</th>');
    expect(out).toContain('<th scope="col">role</th>'); // the key, when a column has no label
    expect(out).toContain('<td>Sajan</td><td>Sales executive</td>');
    expect(out).toContain('<td>kunjumon</td><td>Farmer</td>');
  });

  it('names the table for screen readers', () => {
    expect(renderToStaticMarkup(<TableView {...props} />)).toContain('aria-label="Table: Customers"');
  });

  it('writes a missing cell as empty and does not crash', () => {
    const out = renderToStaticMarkup(<TableView {...props} rows={[{name: 'Sajan'}]} />);
    expect(out).toContain('<td>Sajan</td><td></td>');
  });
});

describe('StatView', () => {
  it('shows the label, the value and the note', () => {
    const out = renderToStaticMarkup(<StatView label="Total sales" value={850} note="Jan to Jun" />);
    expect(out).toContain('Total sales');
    expect(out).toContain('850');
    expect(out).toContain('Jan to Jun');
  });

  it('leaves the note out when there is none', () => {
    const out = renderToStaticMarkup(<StatView label="Best month" value="Jun" />);
    expect(out).toContain('Jun');
    expect(out).not.toContain('stat-note');
  });
});
