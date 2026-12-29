import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

import {FIRST_ROW_Y, GAP, HEIGHT, ROWS, ROW_H, VERDICTS, WIDTH, rowBox, stepRow} from './compare';

const svg = readFileSync(new URL('../../public/diagrams/agui-compare.svg', import.meta.url), 'utf8');

describe('the rows of the comparison', () => {
  it('has eight rows with a job, a verdict and a plain explanation', () => {
    expect(ROWS).toHaveLength(8);
    ROWS.forEach((row) => {
      expect(Object.keys(VERDICTS)).toContain(row.verdict);
      expect(row.why.length).toBeGreaterThan(40);
      expect(row.why.length).toBeLessThan(260);
    });
    expect(new Set(ROWS.map((r) => r.job)).size).toBe(ROWS.length);
  });

  it('uses every verdict at least once, so the picture shows all three colours', () => {
    expect(new Set(ROWS.map((r) => r.verdict))).toEqual(new Set(Object.keys(VERDICTS)));
  });
});

describe('where a row sits on the picture', () => {
  it('turns pixels of the drawing into percentages, so it still fits when the picture is scaled', () => {
    const first = rowBox(0);
    expect(first.top).toBe(`${(FIRST_ROW_Y / HEIGHT) * 100}%`);
    expect(first.height).toBe(`${(ROW_H / HEIGHT) * 100}%`);
    expect(first.left).toBe(`${(24 / WIDTH) * 100}%`);
    expect(first.width).toBe(`${((WIDTH - 48) / WIDTH) * 100}%`);
  });

  it('puts each row one row and one gap below the one before, and the last inside the drawing', () => {
    const tops = ROWS.map((_, i) => FIRST_ROW_Y + i * (ROW_H + GAP));
    ROWS.forEach((_, i) => expect(rowBox(i).top).toBe(`${(tops[i] / HEIGHT) * 100}%`));
    expect(tops[tops.length - 1] + ROW_H).toBeLessThan(HEIGHT);
  });
});

describe('stepping through the rows', () => {
  it('moves by one and stops at both ends instead of wrapping', () => {
    expect(stepRow(0, 1)).toBe(1);
    expect(stepRow(3, -1)).toBe(2);
    expect(stepRow(0, -1)).toBe(0);
    expect(stepRow(ROWS.length - 1, 1)).toBe(ROWS.length - 1);
  });
});

// The drawing is made by OpenPencil from ask-diagrams/src/agui-compare.jsx. These numbers and the
// words in the page must match it, or the highlight lands on the wrong row.
describe('the checked-in drawing', () => {
  it('has the size the page assumes', () => {
    expect(svg).toContain(`width="${WIDTH}" height="${HEIGHT}" viewBox="0 0 ${WIDTH} ${HEIGHT}"`);
  });

  it('names every job that the page explains', () => {
    // A long job is wrapped over several lines (one tspan each), so compare whole pieces of text, not one tag.
    const texts = [...svg.matchAll(/<text[^>]*>([\s\S]*?)<\/text>/g)].map((m) =>
      m[1].replace(/<\/tspan>\s*<tspan[^>]*>/g, ' ').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim(),
    );
    ROWS.forEach((row) => expect(texts).toContain(row.job));
  });
});
