import {describe, expect, it} from 'vitest';
import {DEFAULTS, readConfig} from './config';

describe('readConfig', () => {
  it('has the fade on by default', () => {
    expect(DEFAULTS.staggerWidgets).toBe(true);
    expect(readConfig('').staggerWidgets).toBe(true);
  });

  it('has no transport setting: the page always talks AG-UI, and an old ?transport= link changes nothing', () => {
    expect(DEFAULTS).toEqual({staggerWidgets: true});
    expect(readConfig('?transport=sse')).toEqual({staggerWidgets: true});
    expect(readConfig('?transport=ag-ui&stagger=off')).toEqual({staggerWidgets: false});
  });

  it.each(['?stagger=off', '?stagger=0', '?stagger=false', '?x=1&stagger=OFF'])('turns the fade off with %s', (search) => {
    expect(readConfig(search).staggerWidgets).toBe(false);
  });

  it.each(['?stagger=on', '?stagger=1', '?stagger=true'])('turns the fade on with %s', (search) => {
    expect(readConfig(search, {staggerWidgets: false}).staggerWidgets).toBe(true);
  });

  it('keeps the default when the value is not one it knows', () => {
    expect(readConfig('?stagger=maybe').staggerWidgets).toBe(true);
    expect(readConfig('?stagger=maybe', {staggerWidgets: false}).staggerWidgets).toBe(false);
  });
});
