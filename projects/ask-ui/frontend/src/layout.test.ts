import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

import {DEFAULT_LAYOUT, LAYOUTS, applyLayout, currentLayout, initialLayout} from './layout';

// Same stand-ins as theme.test.ts: the tests run in node, so the page's document and localStorage are faked.
let stored: Record<string, string>;
let root: {dataset: Record<string, string>};

beforeEach(() => {
  stored = {};
  root = {dataset: {}};
  vi.stubGlobal('document', {documentElement: root});
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => stored[key] ?? null,
    setItem: (key: string, value: string) => {
      stored[key] = value;
    },
  });
});
afterEach(() => vi.unstubAllGlobals());

describe('the layouts the page offers', () => {
  it('has Automatic as the default, listed first, then the side rail and the bottom dock', () => {
    expect(DEFAULT_LAYOUT).toBe('auto');
    expect(LAYOUTS.map((layout) => layout.id)).toEqual(['auto', 'rail', 'dock']);
    expect(LAYOUTS[0].name).toContain('default');
    expect(LAYOUTS.filter((layout) => layout.name.includes('default'))).toHaveLength(1);
  });
});

describe('which layout the page opens with', () => {
  it('is Automatic when nothing was asked and nothing was chosen before', () => {
    expect(initialLayout(null)).toBe('auto');
  });

  it('is the layout asked for in the address, over the one chosen before', () => {
    stored['ask-ui-layout'] = 'dock';
    expect(initialLayout('rail')).toBe('rail');
  });

  it('is the layout chosen last time when the address asks for none', () => {
    stored['ask-ui-layout'] = 'dock';
    expect(initialLayout(null)).toBe('dock');
  });

  it('ignores a name it does not know, in the address or in storage', () => {
    stored['ask-ui-layout'] = 'floating';
    expect(initialLayout('sidebar')).toBe('auto');
  });

  it('still opens when storage is switched off', () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('off');
      },
      setItem: () => {
        throw new Error('off');
      },
    });
    expect(initialLayout(null)).toBe('auto');
    expect(() => applyLayout('dock')).not.toThrow();
    expect(root.dataset.layout).toBe('dock');
  });
});

describe('choosing a layout', () => {
  it('puts it on the page and remembers it for the next visit', () => {
    applyLayout('rail');
    expect(root.dataset.layout).toBe('rail');
    expect(stored['ask-ui-layout']).toBe('rail');
  });

  it('reads the layout the page has now, Automatic before one was set', () => {
    expect(currentLayout()).toBe('auto');
    root.dataset.layout = 'dock';
    expect(currentLayout()).toBe('dock');
  });
});
