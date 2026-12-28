import {createComponentImplementation} from '@a2ui/react';
import {CommonSchemas} from '@a2ui/web_core/v1_0';
import {useState} from 'react';
import {z} from 'zod';

import {SelectView, type Option} from './SelectView';

// A dropdown for the agent's forms. The basic A2UI catalog has none (its ChoicePicker is a
// list of checkboxes or chips), so the page adds one. `value` is a plain string bound to the
// data model, like a TextField, so the submit button passes it the same way.
export const SelectApi = {
  name: 'Select',
  schema: z.object({
    label: CommonSchemas.DynamicString.optional(),
    value: CommonSchemas.DynamicString,
    options: z.array(z.object({label: z.string(), value: z.string()})).min(1),
    placeholder: z.string().optional(),
    ...CommonSchemas.Checkable.shape, // '@checks' in v1.0, so the Select can block the submit button
  }),
};

export const Select = createComponentImplementation(SelectApi, ({props, accessibilityRef, validationErrorsRef}) => {
  // Show what is wrong only after the user has been at the field, not on a fresh form.
  const [touched, setTouched] = useState(false);
  return (
    <SelectView
      label={props.label}
      options={props.options as Option[]}
      value={props.value ?? ''}
      placeholder={props.placeholder}
      errors={touched ? props.validationErrors : undefined}
      touched={touched}
      onChange={(v) => {
        setTouched(true);
        props.setValue(v);
      }}
      onBlur={() => setTouched(true)}
      selectRef={accessibilityRef as never}
      errorRef={validationErrorsRef as never}
    />
  );
});
