import {MessageProcessor} from '@a2ui/web_core';
import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {SelectView} from './SelectView';
import {askCatalog, ASK_CATALOG_ID, basicCatalog} from './catalog';

const required = (path: string) => ({
  condition: {'@call': 'required', args: {value: {'@path': path}}},
  message: 'Please fill in: Customer',
});

const formMessage = (extra: Record<string, unknown> = {}) => ({
  version: '1.0' as const,
  createSurface: {
    surfaceId: 'ask-1',
    catalogId: basicCatalog.id,
    dataModel: {form: {customer_name: ''}},
    components: [
      {id: 'root', component: 'Card', child: 'col'},
      {id: 'col', component: 'Column', children: ['field_customer_name', 'go_label', 'go']},
      {
        id: 'field_customer_name',
        '@catalogId': ASK_CATALOG_ID,
        component: 'Select',
        label: 'Customer',
        value: {'@path': '/form/customer_name'},
        options: [
          {label: 'Sajan', value: 'Sajan'},
          {label: 'kunjumon', value: 'kunjumon'},
        ],
        '@checks': [required('/form/customer_name')],
        ...extra,
      },
      {id: 'go_label', component: 'Text', text: 'Continue'},
      {
        id: 'go',
        component: 'Button',
        child: 'go_label',
        variant: 'primary',
        action: {event: {name: 'user_answer', context: {customer_name: {'@path': '/form/customer_name'}}}},
        '@checks': [required('/form/customer_name')],
      },
    ],
  },
});

async function process(message: object) {
  const processor = new MessageProcessor([basicCatalog, askCatalog]);
  await processor.processMessagesAsync([message] as never);
  return processor;
}

describe('Select in the page catalog', () => {
  it('is known next to the other components', () => {
    expect(askCatalog.components.has('Select')).toBe(true);
  });

  it('accepts a form with a dropdown, bound to the data model, and keeps the surface', async () => {
    const processor = await process(formMessage());
    expect(processor.model.surfacesMap.has('ask-1')).toBe(true);
  });

  it('rejects a dropdown with no options', async () => {
    await expect(process(formMessage({options: []}))).rejects.toThrow();
  });

  it('rejects a dropdown with no value binding', async () => {
    await expect(process(formMessage({value: undefined}))).rejects.toThrow();
  });
});

describe('SelectView', () => {
  const options = [
    {label: 'Sajan', value: 'Sajan'},
    {label: 'kunjumon', value: 'kunjumon'},
  ];

  it('shows the label, a disabled choose-one entry and every option', () => {
    const out = renderToStaticMarkup(<SelectView label="Customer" options={options} value="" onChange={() => {}} />);
    expect(out).toContain('Customer');
    expect(out).toMatch(/<option value="" disabled=""[^>]*>Choose one<\/option>/);
    expect(out).toContain('<option value="Sajan">Sajan</option>');
    expect(out).toContain('<option value="kunjumon">kunjumon</option>');
  });

  it('uses the given placeholder for the empty entry', () => {
    const out = renderToStaticMarkup(
      <SelectView label="Customer" options={options} value="" placeholder="Pick a customer" onChange={() => {}} />,
    );
    expect(out).toContain('Pick a customer');
  });

  it('marks the chosen option as selected', () => {
    const out = renderToStaticMarkup(<SelectView label="Customer" options={options} value="kunjumon" onChange={() => {}} />);
    expect(out).toMatch(/<option value="kunjumon" selected="">kunjumon<\/option>/);
  });

  it('shows what is wrong, after the user has touched it', () => {
    const out = renderToStaticMarkup(
      <SelectView label="Customer" options={options} value="" errors={['Please fill in: Customer']} onChange={() => {}} />,
    );
    expect(out).toContain('Please fill in: Customer');
    expect(out).toContain('aria-invalid="true"');
  });

  it('marks the field as touched only after the user has been at it, so the red border waits', () => {
    const fresh = renderToStaticMarkup(<SelectView label="Customer" options={options} value="" onChange={() => {}} />);
    const touched = renderToStaticMarkup(<SelectView label="Customer" options={options} value="" touched onChange={() => {}} />);
    expect(fresh).not.toContain('data-touched');
    expect(touched).toContain('data-touched');
  });
});
