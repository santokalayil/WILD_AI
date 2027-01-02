import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

const css = readFileSync(new URL('./theme.css', import.meta.url), 'utf8');
const START = '/* side rail */';
const END = '/* end side rail */';
const begin = css.indexOf(START);
const finish = css.indexOf(END);
const rail = begin >= 0 && finish > begin ? css.slice(begin, finish + END.length) : '';

describe('the side rail rules', () => {
  it('are one marked block in the theme stylesheet', () => {
    expect(begin).toBeGreaterThanOrEqual(0);
    expect(finish).toBeGreaterThan(begin);
  });

  it('sit in a single media query for 900 px and up, so a phone never gets them', () => {
    const body = rail.slice(START.length).trimStart();
    expect(body.startsWith('@media (min-width: 900px) {')).toBe(true);
    // the hover rule nested inside is fine; what must not appear is a second width query
    expect(body.match(/@media \(min-width/g)).toHaveLength(1);
    expect(body).not.toContain('max-width');
  });

  it('apply to every layout except the bottom dock, so Automatic and Side rail both get the rail', () => {
    expect(rail).toContain(":not([data-layout='dock'])");
    expect(rail).not.toContain("[data-layout='rail']");
    expect(rail).not.toContain("[data-layout='auto']");
  });

  it('are the only place the stylesheet mentions the layout', () => {
    expect(css.replace(rail, '')).not.toContain('data-layout');
  });
});

describe('the tab icons', () => {
  it('have one for Settings and none left for Devices', () => {
    expect(css).toContain('#tab-settings {');
    expect(css).not.toContain('#tab-devices');
  });
});
