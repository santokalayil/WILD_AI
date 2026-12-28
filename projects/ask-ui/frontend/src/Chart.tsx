import {createComponentImplementation} from '@a2ui/react';
import {CommonSchemas} from '@a2ui/web_core/v1_0';
import {z} from 'zod';

import {ChartView, type Row, type Series} from './ChartView';

// What the agent may send for a Chart, and how it is drawn (see ChartView).
export const ChartApi = {
  name: 'Chart',
  schema: z.object({
    title: CommonSchemas.DynamicString.optional(),
    chartType: z.enum(['bar', 'line', 'pie']),
    xKey: z.string(),
    series: z.array(z.object({key: z.string(), label: z.string().optional()})).min(1),
    data: z.array(z.record(z.string(), z.union([z.string(), z.number()]))),
  }),
};

export const Chart = createComponentImplementation(ChartApi, ({props}) => (
  <ChartView
    title={props.title}
    chartType={props.chartType}
    xKey={props.xKey}
    series={props.series as Series[]}
    data={props.data as Row[]}
  />
));
