import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

// The A2UI package turns the whole page's colour scheme to "light dark" once a surface is drawn. In a dark
// system our own controls then get white text, on the white backgrounds this page gives them (the tab label
// was white on white). So the tab bar and the message box say "light" for themselves.
function rule(file: string, selector: string): string {
  const css = readFileSync(new URL(file, import.meta.url), 'utf8');
  const start = css.indexOf(`${selector} {`);
  return start < 0 ? '' : css.slice(start, css.indexOf('}', start));
}

describe('our own controls stay light', () => {
  it('keeps the tab bar light', () => {
    expect(rule('./shell.css', '.shell-tabs')).toContain('color-scheme: light');
  });

  it('keeps the message box and send button light', () => {
    expect(rule('../index.css', '.composer')).toContain('color-scheme: light');
  });
});
