import type {Ref} from 'react';

// A dropdown the user picks one value from. It knows nothing about A2UI, so it can be tested
// on its own. The first entry is a disabled "Choose one", so an unanswered form is never
// mistaken for an answer. The red border waits until the user has touched the field
// (`data-touched`), because the A2UI host marks a required field invalid from the start.
export type Option = {label: string; value: string};

type SelectViewProps = {
  label?: string;
  options: Option[];
  value: string;
  placeholder?: string;
  errors?: string[];
  touched?: boolean;
  onChange: (value: string) => void;
  onBlur?: () => void;
  selectRef?: Ref<HTMLSelectElement>;
  errorRef?: Ref<HTMLDivElement>;
};

export function SelectView({label, options, value, placeholder, errors, touched, onChange, onBlur, selectRef, errorRef}: SelectViewProps) {
  const hasErrors = Boolean(errors?.length);
  return (
    <label className="select-field" data-touched={touched ? '' : undefined}>
      {label ? <span className="select-label">{label}</span> : null}
      <select
        ref={selectRef}
        value={value}
        aria-invalid={hasErrors ? true : undefined}
        onChange={(e) => onChange(e.target.value)}
        onBlur={onBlur}
      >
        <option value="" disabled>
          {placeholder || 'Choose one'}
        </option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      {hasErrors ? (
        <div className="select-error" ref={errorRef}>
          {errors?.join(' ')}
        </div>
      ) : null}
    </label>
  );
}
