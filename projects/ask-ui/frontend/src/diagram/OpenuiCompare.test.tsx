import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {OpenuiCompare} from './OpenuiCompare';
import {ROWS, VIEWS} from './openui';

const html = (props = {}) => renderToStaticMarkup(<OpenuiCompare {...props} />);

describe('OpenuiCompare', () => {
  it('offers the two views as buttons and starts on what it would replace', () => {
    const out = html();
    VIEWS.forEach((v) => expect(out).toContain(`>${v.label}</button>`));
    expect(out).toMatch(/aria-pressed="true"[^>]*>What it would replace</);
    expect(out).toContain('src="/diagrams/openui-replaces.svg"');
    expect(out).not.toContain('openui-numbers.svg');
    expect(out).toMatch(/alt="[^"]{80,}"/);
  });

  it('says on the first view that we have not tried OpenUI', () => {
    expect(html()).toMatch(/not tried/i);
    expect(html()).not.toContain('row-hit');
  });

  it('on the numbers view, puts one button over each row and marks the chosen one', () => {
    const out = html({initialView: 'numbers', initialRow: 2});
    expect(out).toContain('src="/diagrams/openui-numbers.svg"');
    expect(out.match(/class="row-hit[ "]/g)).toHaveLength(ROWS.length);
    expect(out).toContain(`aria-label="${ROWS[2].job}"`);
    expect(out.match(/class="row-hit active"/g)).toHaveLength(1);
    expect(out).toMatch(new RegExp(`row-hit active"[^>]*aria-label="${ROWS[2].job}"`));
  });

  it('explains the chosen row in words and marks who is ahead', () => {
    const out = html({initialView: 'numbers', initialRow: 4});
    expect(out).toContain(ROWS[4].why);
    expect(out).toContain('Row 5 of 6');
    expect(out).toContain('class="verdict openui"');
    expect(html({initialView: 'numbers', initialRow: 0})).toContain('class="verdict close"');
    expect(html({initialView: 'numbers', initialRow: 5})).toContain('class="verdict caution"');
  });

  it('disables Back on the first row and Next on the last', () => {
    expect(html({initialView: 'numbers', initialRow: 0})).toMatch(/<button[^>]*disabled[^>]*>Back</);
    expect(html({initialView: 'numbers', initialRow: ROWS.length - 1})).toMatch(/<button[^>]*disabled[^>]*>Next</);
    expect(html({initialView: 'numbers', initialRow: 3})).not.toMatch(/<button[^>]*disabled/);
  });
});
