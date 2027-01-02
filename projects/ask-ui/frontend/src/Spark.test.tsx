import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {Spark} from './Spark';

// The mark above "What shall we look at?": one big four-point star and a small one, in a violet-to-blue gradient.
describe('Spark', () => {
  it('is a picture that screen readers skip, with the big star and the small one', () => {
    const out = renderToStaticMarkup(<Spark />);
    expect(out).toMatch(/^<svg[^>]*class="hero-spark"/);
    expect(out).toContain('aria-hidden="true"');
    expect(out.match(/<path /g)).toHaveLength(2);
  });

  it('fills both stars with the gradient it defines, from violet to blue', () => {
    const out = renderToStaticMarkup(<Spark />);
    const id = out.match(/<linearGradient id="([^"]+)"/)?.[1];
    expect(id).toBeTruthy();
    expect(out.match(new RegExp(`fill="url\\(#${id}\\)"`, 'g'))).toHaveLength(2);
    expect(out).toContain('#a78bfa');
    expect(out).toContain('#38bdf8');
  });

  it('gives every copy its own gradient id, because each chat draws one and the hidden ones must not own the fill', () => {
    const out = renderToStaticMarkup(
      <>
        <Spark />
        <Spark />
      </>,
    );
    const ids = [...out.matchAll(/<linearGradient id="([^"]+)"/g)].map((match) => match[1]);
    expect(ids).toHaveLength(2);
    expect(new Set(ids).size).toBe(2);
    expect(ids.every((id) => /^[A-Za-z0-9_-]+$/.test(id))).toBe(true); // no colons: safe inside url(#...)
  });
});
