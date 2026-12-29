// OpenUI against A2UI: what OpenUI would replace in our stack, and the numbers from the benchmark that Thesys ran.
//
// Both pictures are drawn by OpenPencil from ask-diagrams/src/openui-replaces.jsx and openui-numbers.jsx. As with the
// other comparisons, the SVG has no ids on its shapes, so on the numbers picture the drawing uses fixed row heights and
// the page lays a button over each row at the same place, as a percentage so it still fits when the picture is scaled.
// openui.test.ts reads the checked-in SVGs to make sure the sizes, the words and the numbers match.
//
// The numbers are from the benchmark that Thesys (the maker of OpenUI) publishes: six models, 46 briefs, 1,104 runs
// per format. They are not ours. We have not tried OpenUI. The wiki article "OpenUI Against A2UI" has the sources.

export const WIDTH = 680;
export const HEIGHT = 742; // the numbers picture
export const REPLACES_HEIGHT = 611; // the what-it-would-replace picture
export const PAD = 24;
export const ROW_H = 84;
export const GAP = 10;
export const FIRST_ROW_Y = 126;

export const VIEWS = [
  {
    id: 'replaces',
    label: 'What it would replace',
    src: '/diagrams/openui-replaces.svg',
    note: 'From the documentation. We have not tried OpenUI.',
    alt: 'Two columns, today with A2UI and with OpenUI. The page, ask-ui, the agent with its tools and the model stay the same. Only the UI layer changes: A2UI with its catalog and renderer becomes OpenUI Lang with a component library and its own renderer.',
  },
  {
    id: 'numbers',
    label: 'Their benchmark',
    src: '/diagrams/openui-numbers.svg',
    note: 'Run by Thesys, the maker of OpenUI. Choose a row to see what it means.',
    alt: 'Six rows comparing OpenUI and A2UI in a benchmark run by the maker of OpenUI: valid output, blank screens, system prompt size, output per screen, cost, and who ran it, with a bar for each format.',
  },
] as const;

export type ViewId = (typeof VIEWS)[number]['id'];

export type Verdict = 'openui' | 'close' | 'caution';

export const VERDICTS: Record<Verdict, {label: string}> = {
  openui: {label: 'OpenUI ahead'},
  close: {label: 'About even'},
  caution: {label: 'Read with care'},
};

// `job`, `unit` and the two numbers are also written in the drawing. `why` is shown under it: plain words, no quote marks.
export const ROWS: readonly {
  job: string;
  unit: string;
  verdict: Verdict;
  openui: string | null;
  a2ui: string | null;
  why: string;
}[] = [
  {
    job: 'Valid output',
    unit: 'share of tries that were valid',
    verdict: 'close',
    openui: '96.9%',
    a2ui: '95.6%',
    why: 'Both gave valid output in about 96 tries out of 100. A2UI was slightly ahead on two of the six models, and in a draft run the gap was smaller still, so treat it as small.',
  },
  {
    job: 'Blank screens',
    unit: 'of 1,104 runs, fewer is better',
    verdict: 'openui',
    openui: '1 of 1,104',
    a2ui: '37 of 1,104',
    why: 'A run counts as drawn when the renderer that ships with each format shows something that is not blank. A2UI drew nothing in 37 runs and OpenUI in 1.',
  },
  {
    job: 'System prompt size',
    unit: 'tokens, fewer is better',
    verdict: 'openui',
    openui: '5,031',
    a2ui: '12,610',
    why: 'The prompt that teaches the model the format and the components. Ours is already cut down by the slim catalog and can be cached, so this gap should matter less for us (our reading, not measured).',
  },
  {
    job: 'Output per screen',
    unit: 'tokens written for one screen',
    verdict: 'openui',
    openui: '1,362',
    a2ui: '2,823',
    why: 'What the model writes for one screen, about half as much. That finishes sooner and costs less. We already use the compact text form of A2UI, so our gap is probably smaller (not measured).',
  },
  {
    job: 'Cost per 46 screens',
    unit: 'GPT-5.6 Sol, in dollars',
    verdict: 'openui',
    openui: '$3.08',
    a2ui: '$6.84',
    why: 'With the same model, OpenUI cost less on all six models tested, from 1.9 to 2.6 times less, because it writes fewer tokens. The drawing shows one model; the wiki article lists all six.',
  },
  {
    job: 'Who ran it',
    unit: 'and how it was scored',
    verdict: 'caution',
    openui: null,
    a2ui: null,
    why: 'Thesys ran it and scored every run with its own OpenUI parser, on a catalog from its own library. The raw outputs are published, so others can score them again. The A2UI version and format may differ from ours.',
  },
];

const pct = (pixels: number, of: number) => `${(pixels / of) * 100}%`;

/** Where row `i` sits over the numbers picture, as CSS percentages of the picture. */
export function rowBox(i: number) {
  const top = FIRST_ROW_Y + i * (ROW_H + GAP);
  return {top: pct(top, HEIGHT), height: pct(ROW_H, HEIGHT), left: pct(PAD, WIDTH), width: pct(WIDTH - 2 * PAD, WIDTH)};
}

/** The row after moving `delta` rows from `row`; it stops at both ends instead of wrapping around. */
export function stepRow(row: number, delta: number, count = ROWS.length): number {
  return Math.min(count - 1, Math.max(0, row + delta));
}
