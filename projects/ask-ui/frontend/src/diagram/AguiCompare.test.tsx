import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {AguiCompare} from './AguiCompare';
import {ROWS, VIEWS} from './compare';

const html = (props = {}) => renderToStaticMarkup(<AguiCompare {...props} />);

describe('AguiCompare', () => {
  it('offers the three views as buttons and starts on our old way', () => {
    const out = html();
    VIEWS.forEach((v) => expect(out).toContain(`>${v.label}</button>`));
    expect(out).toMatch(/aria-pressed="true"[^>]*>Our old way</);
    expect(out).toContain('src="/diagrams/agui-ours.svg"');
    expect(out).not.toContain('agui-compare.svg');
  });

  it('shows the picture of the chosen view, with a description for people who cannot see it', () => {
    const agui = html({initialView: 'agui'});
    expect(agui).toContain('src="/diagrams/agui-agui.svg"');
    expect(agui).toMatch(/alt="[^"]{60,}"/);
    expect(agui).toContain('not this package'); // we use AG-UI, but with our own translator, not the ready-made one
    expect(agui).not.toContain('We have not run AG-UI');
  });

  it('on the side-by-side view, puts one button over each row and marks the chosen one', () => {
    const out = html({initialView: 'compare', initialRow: 2});
    expect(out).toContain('src="/diagrams/agui-compare.svg"');
    expect(out.match(/class="row-hit[ "]/g)).toHaveLength(ROWS.length);
    expect(out).toContain(`aria-label="${ROWS[2].job}"`);
    expect(out.match(/class="row-hit active"/g)).toHaveLength(1);
    expect(out).toMatch(new RegExp(`row-hit active"[^>]*aria-label="${ROWS[2].job}"`));
  });

  it('explains the chosen row in words under the picture', () => {
    const out = html({initialView: 'compare', initialRow: 6});
    expect(out).toContain(ROWS[6].why);
    expect(out).toContain('Row 7 of 8');
  });

  it('disables Back on the first row and Next on the last', () => {
    expect(html({initialView: 'compare', initialRow: 0})).toMatch(/<button[^>]*disabled[^>]*>Back</);
    expect(html({initialView: 'compare', initialRow: ROWS.length - 1})).toMatch(/<button[^>]*disabled[^>]*>Next</);
    expect(html({initialView: 'compare', initialRow: 3})).not.toMatch(/<button[^>]*disabled/);
  });

  it('has no row buttons on the other two views', () => {
    expect(html()).not.toContain('row-hit');
    expect(html({initialView: 'agui'})).not.toContain('row-hit');
  });
});
