import {createComponentImplementation} from '@a2ui/react';
import {CommonSchemas} from '@a2ui/web_core/v1_0';
import {z} from 'zod';

import {TableView, type Cells, type Column} from './TableView';

// What the agent may send for a Table (its props follow CopilotKit's standard catalog so a
// later swap stays easy), and how it is drawn (see TableView).
export const TableApi = {
  name: 'Table',
  schema: z.object({
    title: CommonSchemas.DynamicString.optional(),
    columns: z.array(z.object({key: z.string(), label: z.string().optional()})).min(1),
    rows: z.array(z.record(z.string(), z.union([z.string(), z.number()]))),
  }),
};

export const Table = createComponentImplementation(TableApi, ({props}) => (
  <TableView title={props.title} columns={props.columns as Column[]} rows={props.rows as Cells[]} />
));
