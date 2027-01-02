import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {LAYOUTS} from './layout';
import {Settings} from './Settings';
import {THEMES} from './theme';

const html = () => renderToStaticMarkup(<Settings />);

describe('Settings', () => {
  it('has a title and a picker for the look and one for the layout', () => {
    const out = html();
    expect(out).toContain('<h2>Settings</h2>');
    expect(out).toMatch(/<label[^>]*>Look<select/);
    expect(out).toMatch(/<label[^>]*>Layout<select/);
  });

  it('offers every look and every layout', () => {
    const out = html();
    for (const {name} of THEMES) expect(out).toContain(`>${name}</option>`);
    for (const {name} of LAYOUTS) expect(out).toContain(`>${name}</option>`);
  });

  it('starts on the default look and the default layout', () => {
    const out = html();
    expect(out).toMatch(/<option value="flat" selected/);
    expect(out).toMatch(/<option value="auto" selected/);
  });

  it('says the layout only changes wide screens', () => {
    expect(html()).toContain('900 px');
  });
});
