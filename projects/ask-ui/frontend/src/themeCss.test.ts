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

// The small marks (beside the title, and the round chat-list button on a phone) are the same spark as the big one above
// the heading. Their shape is defined once, as a mask, and painted with the same violet-to-blue gradient.
function block(selector: string): string {
  const start = css.indexOf(`${selector} {`);
  return start < 0 ? '' : css.slice(start, css.indexOf('}', start));
}

describe('the spark in the small marks', () => {
  it('has its shape defined once, as a mask holding the big star and the small one', () => {
    expect(css.match(/--spark-mask:/g)).toHaveLength(1);
    const uri = css.match(/--spark-mask: url\("data:image\/svg\+xml,([^"]+)"\)/)?.[1] ?? '';
    const svg = decodeURIComponent(uri);
    expect(svg).toContain('M56 10 C60 42 76 56 106 60'); // the big star, as in Spark.tsx
    expect(svg).toContain('M98 14 C99.5 24 104 28 114 29.5'); // the small one
  });

  it('draws the mark beside the title with that mask and the gradient, not as a round dot', () => {
    const rule = block(":root[data-theme] .chat h1::before");
    expect(rule).toContain('var(--spark-mask)');
    expect(rule).toContain('#a78bfa');
    expect(rule).toContain('#38bdf8');
    expect(rule).not.toContain('border-radius');
  });

  it('draws the mark inside the phone\'s chat-list button the same way', () => {
    const rule = block('.drawer-dot::after');
    expect(rule).toContain('var(--spark-mask)');
    expect(rule).toContain('#a78bfa');
    expect(rule).not.toContain('border-radius');
  });
});
