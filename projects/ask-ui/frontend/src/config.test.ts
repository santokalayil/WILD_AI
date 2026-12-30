import {describe, expect, it} from 'vitest';
import {DEFAULTS, readConfig} from './config';

describe('readConfig', () => {
  it('has the fade on by default', () => {
    expect(DEFAULTS.staggerWidgets).toBe(true);
    expect(readConfig('').staggerWidgets).toBe(true);
  });

  it('uses our own stream by default, and AG-UI with ?transport=ag-ui', () => {
    expect(DEFAULTS.transport).toBe('sse');
    expect(readConfig('').transport).toBe('sse');
    expect(readConfig('?transport=ag-ui').transport).toBe('ag-ui');
    expect(readConfig('?transport=AG-UI&stagger=off')).toEqual({staggerWidgets: false, transport: 'ag-ui'});
  });

  it('can switch back from a different default, and keeps the default for a value it does not know', () => {
    expect(readConfig('?transport=sse', {staggerWidgets: true, transport: 'ag-ui'}).transport).toBe('sse');
    expect(readConfig('?transport=carrier-pigeon').transport).toBe('sse');
    expect(readConfig('?transport=carrier-pigeon', {staggerWidgets: true, transport: 'ag-ui'}).transport).toBe('ag-ui');
  });

  it.each(['?stagger=off', '?stagger=0', '?stagger=false', '?x=1&stagger=OFF'])('turns the fade off with %s', (search) => {
    expect(readConfig(search).staggerWidgets).toBe(false);
  });

  it.each(['?stagger=on', '?stagger=1', '?stagger=true'])('turns the fade on with %s', (search) => {
    expect(readConfig(search, {...DEFAULTS, staggerWidgets: false}).staggerWidgets).toBe(true);
  });

  it('keeps the default when the value is not one it knows', () => {
    expect(readConfig('?stagger=maybe').staggerWidgets).toBe(true);
    expect(readConfig('?stagger=maybe', {...DEFAULTS, staggerWidgets: false}).staggerWidgets).toBe(false);
  });
});
