import {describe, expect, it} from 'vitest';
import {DEFAULTS, readConfig} from './config';

describe('readConfig', () => {
  it('has the fade on by default', () => {
    expect(DEFAULTS.staggerWidgets).toBe(true);
    expect(readConfig('').staggerWidgets).toBe(true);
  });

  it('has no transport setting: the page always talks AG-UI, and an old ?transport= link changes nothing', () => {
    expect(DEFAULTS).toEqual({staggerWidgets: true, showReasoning: true, showToolCalls: true, progress: 'inline'});
    expect(readConfig('?transport=sse')).toEqual({staggerWidgets: true, showReasoning: true, showToolCalls: true, progress: 'inline'});
    expect(readConfig('?transport=ag-ui&stagger=off')).toEqual({staggerWidgets: false, showReasoning: true, showToolCalls: true, progress: 'inline'});
  });

  it('shows the reasoning summary by default and hides it with ?reasoning=off', () => {
    expect(readConfig('').showReasoning).toBe(true);
    expect(readConfig('?reasoning=off').showReasoning).toBe(false);
    expect(readConfig('?reasoning=0&stagger=on')).toEqual({staggerWidgets: true, showReasoning: false, showToolCalls: true, progress: 'inline'});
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
    expect(readConfig('?progress=bottom', {...DEFAULTS, progress: 'off'}).progress).toBe('bottom');
    expect(readConfig('?progress=sideways', {...DEFAULTS, progress: 'off'}).progress).toBe('off');
  });
});
