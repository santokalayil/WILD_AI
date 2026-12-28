import {createComponentImplementation} from '@a2ui/react';
import {z} from 'zod';

import {StatView} from './StatView';

// What the agent may send for a Stat, and how it is drawn (see StatView). Several of them sit
// side by side in a basic-catalog Row.
export const StatApi = {
  name: 'Stat',
  schema: z.object({
    label: z.string().min(1),
    value: z.union([z.string(), z.number()]),
    note: z.string().optional(),
  }),
};

export const Stat = createComponentImplementation(StatApi, ({props}) => (
  <StatView label={props.label} value={props.value} note={props.note} />
));
