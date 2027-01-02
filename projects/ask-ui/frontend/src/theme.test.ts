import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

import {DEFAULT_THEME, THEMES, applyTheme, initialTheme} from './theme';

// The tests run in node, so the two things the page has (a document and a localStorage) are stood in for here.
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

describe('the looks the page offers', () => {
  it('has Flat as the default, listed first, and five looks with different ids', () => {
    expect(DEFAULT_THEME).toBe('flat');
    expect(THEMES[0].id).toBe(DEFAULT_THEME);
    expect(THEMES[0].name).toContain('default');
    expect(THEMES.filter((theme) => theme.name.includes('default'))).toHaveLength(1);
    expect(THEMES).toHaveLength(5);
    expect(new Set(THEMES.map((theme) => theme.id)).size).toBe(5);
  });
});

describe('which look the page opens with', () => {
  it('is the default look when nothing was asked and nothing was chosen before', () => {
    expect(initialTheme(null)).toBe(DEFAULT_THEME);
  });

  it('is the look asked for in the address, over the one chosen before', () => {
    stored['ask-ui-theme'] = 'night';
    expect(initialTheme('glass')).toBe('glass');
  });

  it('is the look chosen last time when the address asks for none', () => {
    stored['ask-ui-theme'] = 'flat';
    expect(initialTheme(null)).toBe('flat');
  });

  it('ignores a name it does not know, in the address or in storage', () => {
    stored['ask-ui-theme'] = 'hacker';
    expect(initialTheme('classic')).toBe(DEFAULT_THEME); // classic is handled by the page, it is not one of the looks
    expect(initialTheme(null)).toBe(DEFAULT_THEME);
  });

  it('is the default look when storage is switched off', () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('blocked');
      },
    });
    expect(initialTheme(null)).toBe(DEFAULT_THEME);
  });

  it('still opens a look chosen earlier, such as Neumorphism, now that it is not the default', () => {
    stored['ask-ui-theme'] = 'neu';
    expect(initialTheme(null)).toBe('neu');
  });
});

describe('choosing a look', () => {
  it('puts it on the page and remembers it', () => {
    applyTheme('mono');
    expect(root.dataset.theme).toBe('mono');
    expect(stored['ask-ui-theme']).toBe('mono');
  });

  it('still puts it on the page when storage is switched off', () => {
    vi.stubGlobal('localStorage', {
      setItem: () => {
        throw new Error('blocked');
      },
    });
    applyTheme('glass');
    expect(root.dataset.theme).toBe('glass');
  });
});
