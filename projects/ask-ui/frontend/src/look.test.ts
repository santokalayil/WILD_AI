import {describe, expect, it} from 'vitest';

import {isLookOnly} from './look';

// Widgets that are only there to be looked at are laid out together, side by side. A widget that asks the user something
// is never grouped, so a form keeps its own place in the chat.
describe('is a widget only for looking at', () => {
  it('is true for a chart, a table, a number or a picture', () => {
    for (const type of ['Chart', 'Table', 'Stat', 'Image']) expect(isLookOnly(['Card', type])).toBe(true);
  });

  it('is true when several such parts are together', () => {
    expect(isLookOnly(['Table', 'Stat', 'Text'])).toBe(true);
  });

  it('is false for a form, even with a chart in it', () => {
    expect(isLookOnly(['Chart', 'TextField'])).toBe(false);
    expect(isLookOnly(['Table', 'Button'])).toBe(false);
  });

  it('is false for every kind of input', () => {
    for (const type of ['Button', 'TextField', 'CheckBox', 'ChoicePicker', 'Slider', 'DateTimeInput', 'Select']) {
      expect(isLookOnly(['Stat', type])).toBe(false);
    }
  });

  it('is false for words alone and for nothing', () => {
    expect(isLookOnly(['Text', 'Card'])).toBe(false);
    expect(isLookOnly([])).toBe(false);
  });
});
