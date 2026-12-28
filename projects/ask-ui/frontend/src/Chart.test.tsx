import {MessageProcessor} from '@a2ui/web_core';
import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {ChartView} from './ChartView';
import {askCatalog, basicCatalog, ASK_CATALOG_ID} from './catalog';

const chartMessage = (extra: Record<string, unknown> = {}) => ({
  version: '1.0' as const,
  createSurface: {
    surfaceId: 'chart-1',
    catalogId: basicCatalog.id,
    components: [
      {id: 'root', component: 'Card', child: 'chart'},
      {
        id: 'chart',
        '@catalogId': ASK_CATALOG_ID,
        component: 'Chart',
        title: 'Sales by month',
        chartType: 'bar',
        xKey: 'month',
        series: [{key: 'sales', label: 'Sales'}],
        data: [
          {month: 'Jan', sales: 120},
          {month: 'Feb', sales: 90},
        ],
        ...extra,
      },
    ],
  },
});

async function process(message: object) {
  const processor = new MessageProcessor([basicCatalog, askCatalog]);
  await processor.processMessagesAsync([message] as never);
  return processor;
}

describe('page catalog', () => {
  it('has the Chart and none of the basic components', () => {
    expect(askCatalog.components.has('Chart')).toBe(true);
    expect(askCatalog.components.has('Card')).toBe(false);
    expect(askCatalog.id).toBe(ASK_CATALOG_ID);
  });

  it('accepts a chart message and keeps the surface', async () => {
    const processor = await process(chartMessage());
    expect(processor.model.surfacesMap.has('chart-1')).toBe(true);
  });

  it('still accepts a surface that uses only the basic catalog', async () => {
    const processor = new MessageProcessor([basicCatalog, askCatalog]);
    await processor.processMessagesAsync([
      {
        version: '1.0',
        createSurface: {
          surfaceId: 'plain',
          catalogId: basicCatalog.id,
          components: [{id: 'root', component: 'Text', text: 'hello'}],
        },
      },
    ] as never);
    expect(processor.model.surfacesMap.has('plain')).toBe(true);
  });

  it('rejects an unknown chart type', async () => {
    await expect(process(chartMessage({chartType: 'radar'}))).rejects.toThrow(/chartType|radar|invalid/i);
  });

  it('rejects a chart with no series', async () => {
    await expect(process(chartMessage({series: []}))).rejects.toThrow();
  });
});

describe('ChartView', () => {
  const props = {
    title: 'Sales by month',
    chartType: 'bar' as const,
    xKey: 'month',
    series: [{key: 'sales', label: 'Sales'}],
    data: [
      {month: 'Jan', sales: 120},
      {month: 'Feb', sales: 90},
    ],
  };

  it('shows the title and writes the numbers out in a table', () => {
    const out = renderToStaticMarkup(<ChartView {...props} />);
    expect(out).toContain('Sales by month');
    expect(out).toContain('aria-label="Chart: Sales by month"');
    expect(out).toContain('<th>Sales</th>');
    expect(out).toContain('<td>Jan</td><td>120</td>');
  });

  it('uses the key when a series has no label', () => {
    const out = renderToStaticMarkup(<ChartView {...props} series={[{key: 'sales'}]} />);
    expect(out).toContain('<th>sales</th>');
  });
});
