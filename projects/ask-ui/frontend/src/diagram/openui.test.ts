import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

import {FIRST_ROW_Y, GAP, HEIGHT, REPLACES_HEIGHT, ROWS, ROW_H, VERDICTS, VIEWS, WIDTH, rowBox, stepRow} from './openui';

const read = (name: string) => readFileSync(new URL(`../../public/diagrams/${name}`, import.meta.url), 'utf8');
const numbers = read('openui-numbers.svg');
const replaces = read('openui-replaces.svg');

// Whole pieces of text, one per <text>: a wrapped label is several tspans, so join them first.
const textsOf = (svg: string) =>
  [...svg.matchAll(/<text[^>]*>([\s\S]*?)<\/text>/g)].map((m) =>
    m[1].replace(/<\/tspan>\s*<tspan[^>]*>/g, ' ').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim(),
  );

describe('the two views', () => {
  it('are what it would replace and the numbers, each described for people who cannot see it', () => {
    expect(VIEWS.map((v) => v.id)).toEqual(['replaces', 'numbers']);
    VIEWS.forEach((v) => {
      expect(v.alt.length).toBeGreaterThan(80);
      expect(v.src).toMatch(/^\/diagrams\/openui-.*\.svg$/);
    });
  });

  it('say plainly that we have not tried OpenUI and who ran the numbers', () => {
    expect(VIEWS[0].note).toMatch(/not tried/i);
    expect(VIEWS[1].note).toMatch(/Thesys/);
  });
});

describe('the rows of the numbers', () => {
  it('has six rows with a job, a unit, a verdict and a plain explanation', () => {
    expect(ROWS).toHaveLength(6);
    ROWS.forEach((row) => {
      expect(Object.keys(VERDICTS)).toContain(row.verdict);
      expect(row.why.length).toBeGreaterThan(40);
      expect(row.why.length).toBeLessThan(330);
      expect(row.why).not.toMatch(/['"&<>]/); // plain words: nothing that markup would rewrite
      expect(row.unit.length).toBeGreaterThan(8);
    });
    expect(new Set(ROWS.map((r) => r.job)).size).toBe(ROWS.length);
  });

  it('uses every verdict at least once, and is honest that one row is about how far to trust it', () => {
    expect(new Set(ROWS.map((r) => r.verdict))).toEqual(new Set(Object.keys(VERDICTS)));
    expect(ROWS[ROWS.length - 1].verdict).toBe('caution');
  });

  it('has a number for each format on every row but the last', () => {
    ROWS.slice(0, -1).forEach((r) => {
      expect(r.openui).toBeTruthy();
      expect(r.a2ui).toBeTruthy();
    });
    expect(ROWS[ROWS.length - 1].openui).toBeNull();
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

// The drawings are made by OpenPencil from ask-diagrams/src/openui-numbers.jsx and openui-replaces.jsx. The numbers
// and the words in the page must match them, or the highlight lands on the wrong row or a number is shown wrongly.
describe('the checked-in drawing of the numbers', () => {
  it('has the size the page assumes', () => {
    expect(numbers).toContain(`width="${WIDTH}" height="${HEIGHT}" viewBox="0 0 ${WIDTH} ${HEIGHT}"`);
  });

  it('writes every job and every unit that the page explains', () => {
    const texts = textsOf(numbers);
    ROWS.forEach((row) => {
      expect(texts).toContain(row.job);
      expect(texts).toContain(row.unit);
    });
  });

  it('writes the number of each format exactly as the page does', () => {
    const texts = textsOf(numbers);
    ROWS.forEach((row) => {
      if (row.openui) expect(texts).toContain(row.openui);
      if (row.a2ui) expect(texts).toContain(row.a2ui);
    });
  });
});

describe('the checked-in drawing of what it would replace', () => {
  it('has the size the page assumes', () => {
    expect(replaces).toContain(`width="${WIDTH}" height="${REPLACES_HEIGHT}" viewBox="0 0 ${WIDTH} ${REPLACES_HEIGHT}"`);
  });

  it('names the parts that change and says the rest stays', () => {
    const texts = textsOf(replaces);
    ['A2UI', 'OpenUI Lang', '@a2ui/react', '@openuidev/react-lang'].forEach((w) =>
      expect(texts.some((t) => t.includes(w)), w).toBe(true),
    );
    expect(texts.filter((t) => /^Unchanged/.test(t)).length).toBeGreaterThanOrEqual(3);
  });
});
