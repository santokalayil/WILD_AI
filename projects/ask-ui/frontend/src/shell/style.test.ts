import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

// The A2UI package sets the page's colour scheme to "light dark" once a surface is drawn, so in a dark system
// its widgets (charts, tables, forms) turn dark while everything else on this page, whose colours are all
// fixed light ones, stays white. In the same state our tab label was white on white. The page says "light"
// at the root, which wins over the package's rule, so the page and the widgets agree.
function rule(file: string, selector: string): string {
  const css = readFileSync(new URL(file, import.meta.url), 'utf8');
  const start = css.indexOf(`${selector} {`);
  return start < 0 ? '' : css.slice(start, css.indexOf('}', start));
}

describe('the page is light, whatever the system says', () => {
  it('says so at the root, so the A2UI widgets stay light too', () => {
    expect(rule('../index.css', ':root')).toContain('color-scheme: light');
  });
});
