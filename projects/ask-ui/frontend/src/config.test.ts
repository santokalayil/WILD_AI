import {describe, expect, it} from 'vitest';
import {DEFAULTS, readConfig} from './config';

describe('readConfig', () => {
  it('has the fade on by default', () => {
    expect(DEFAULTS.staggerWidgets).toBe(true);
    expect(readConfig('').staggerWidgets).toBe(true);
  });

  it('has no transport setting: the page always talks AG-UI, and an old ?transport= link changes nothing', () => {
    expect(DEFAULTS).toEqual({staggerWidgets: true, showReasoning: true, showToolCalls: true, progress: 'inline', starters: DEFAULTS.starters});
    expect(readConfig('?transport=sse')).toEqual({staggerWidgets: true, showReasoning: true, showToolCalls: true, progress: 'inline', starters: DEFAULTS.starters});
    expect(readConfig('?transport=ag-ui&stagger=off')).toEqual({staggerWidgets: false, showReasoning: true, showToolCalls: true, progress: 'inline', starters: DEFAULTS.starters});
  });

  it('shows the reasoning summary by default and hides it with ?reasoning=off', () => {
    expect(readConfig('').showReasoning).toBe(true);
    expect(readConfig('?reasoning=off').showReasoning).toBe(false);
    expect(readConfig('?reasoning=0&stagger=on')).toEqual({staggerWidgets: true, showReasoning: false, showToolCalls: true, progress: 'inline', starters: DEFAULTS.starters});
    expect(readConfig('?reasoning=maybe').showReasoning).toBe(true); // an unknown value keeps the default
  });

  it('shows the list of tool calls by default and hides it with ?calls=off', () => {
    expect(DEFAULTS.showToolCalls).toBe(true);
    expect(readConfig('').showToolCalls).toBe(true);
    expect(readConfig('?calls=off').showToolCalls).toBe(false);
    expect(readConfig('?calls=0').showToolCalls).toBe(false);
    expect(readConfig('?calls=on', {...DEFAULTS, showToolCalls: false}).showToolCalls).toBe(true);
    expect(readConfig('?calls=maybe').showToolCalls).toBe(true); // an unknown value keeps the default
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

  it('puts the steps and the reasoning inside each turn by default, and ?progress= moves or removes them', () => {
    expect(DEFAULTS.progress).toBe('inline');
    expect(readConfig('?progress=inline').progress).toBe('inline');
    expect(readConfig('?progress=bottom').progress).toBe('bottom');
    expect(readConfig('?progress=OFF').progress).toBe('off');
    expect(readConfig('?progress=sideways').progress).toBe('inline'); // an unknown value keeps the default
    expect(readConfig('?progress=bottom', {...DEFAULTS, progress: 'off', starters: DEFAULTS.starters}).progress).toBe('bottom');
    expect(readConfig('?progress=sideways', {...DEFAULTS, progress: 'off', starters: DEFAULTS.starters}).progress).toBe('off');
  });

  // The buttons on an empty chat. They suit the demo agent, so a client's build changes them here, not in App.tsx.
  it('has three starter questions for the demo agent by default', () => {
    expect(DEFAULTS.starters).toEqual(['Give me the customer details', 'Show the monthly sales as a chart', 'List the customers in a table']);
    expect(readConfig('').starters).toEqual(DEFAULTS.starters);
  });

  it('takes other starters from ?starters=, separated by |, for one visit', () => {
    expect(readConfig('?starters=Hello|Show%20the%20sales').starters).toEqual(['Hello', 'Show the sales']);
  });

  it('drops blank starters and trims the rest', () => {
    expect(readConfig('?starters=%20one%20||two|%20').starters).toEqual(['one', 'two']);
  });

  it('shows no starters with ?starters=off, and keeps the defaults when the value is empty', () => {
    expect(readConfig('?starters=off').starters).toEqual([]);
    expect(readConfig('?starters=').starters).toEqual(DEFAULTS.starters);
    expect(readConfig('?starters=|').starters).toEqual(DEFAULTS.starters);
  });

  it('uses the defaults a client build passes in', () => {
    const client = {...DEFAULTS, starters: ['Track my order']};
    expect(readConfig('', client).starters).toEqual(['Track my order']);
    expect(readConfig('?starters=off', client).starters).toEqual([]);
  });

  it('can be given no starters at all', () => {
    expect(readConfig('', {...DEFAULTS, starters: []}).starters).toEqual([]);
  });
});
