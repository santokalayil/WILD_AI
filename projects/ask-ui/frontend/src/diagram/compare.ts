// The rows of the "same job, side by side" picture, and where each one sits on it.
//
// The picture is drawn by OpenPencil from ask-diagrams/src/agui-compare.jsx. OpenPencil's SVG has no ids on its
// shapes, so the page cannot highlight a shape inside it. Instead the drawing uses fixed row heights, and the
// page lays a button over each row at the same place, as a percentage so it still fits when the picture is
// scaled. These numbers must match the drawing; compare.test.ts reads the checked-in SVG to make sure.

export const WIDTH = 680;
export const HEIGHT = 834;
export const PAD = 24; // space around the drawing
export const ROW_H = 72;
export const GAP = 10; // between rows
export const FIRST_ROW_Y = 126;

// The three views of the explainer. `alt` describes the picture for people who cannot see it.
export const VIEWS = [
  {
    id: 'ours',
    label: 'Our old way',
    src: '/diagrams/agui-ours.svg',
    note: 'Used until 2026-12-30, then retired. Kept to show what AG-UI replaced.',
    alt: 'Our old way: the page called ask-ui, which called ask-agent. Our own translator, stream.py, turned what LangGraph streams into six events of our own. Since 2026-12-30 the same agent sends AG-UI events instead. Shown first so it can be compared with the AG-UI way.',
  },
  {
    id: 'agui',
    label: 'AG-UI way',
    src: '/diagrams/agui-agui.svg',
    note: 'From the documentation. We use AG-UI, but not this package: we kept our own translator and added AG-UI output to it.',
    alt: 'The ready-made AG-UI way with LangGraph: the page uses an AG-UI client, a FastAPI route from the ag-ui-langgraph package translates the LangGraph stream, and a standard set of events comes back to the page. We did not take this route.',
  },
  {
    id: 'compare',
    label: 'Side by side',
    src: '/diagrams/agui-compare.svg',
    note: 'Choose a row to see what it means.',
    alt: 'Eight moments of a turn with what AG-UI sends and what our old stream sent for each, marked as the same idea, a different way, or something AG-UI adds.',
  },
] as const;

export type ViewId = (typeof VIEWS)[number]['id'];

export type Verdict = 'same' | 'different' | 'adds';

export const VERDICTS: Record<Verdict, {label: string}> = {
  same: {label: 'Same idea'},
  different: {label: 'Different way'},
  adds: {label: 'AG-UI adds'},
};

// `job` is also written in the drawing. `why` is shown under it: plain words, no quote marks.
export const ROWS: readonly {job: string; verdict: Verdict; why: string}[] = [
  {
    job: 'Run ends or fails',
    verdict: 'same',
    why: 'Both say when a run is over and when it failed. AG-UI also has a start event; our old stream had none, because the page already knew it had just sent the message. We now send it too.',
  },
  {
    job: 'Words as they are written',
    verdict: 'same',
    why: 'Both send the words in pieces as the model writes them. AG-UI marks the start and the end of each message; our old stream gave every piece the id of its message instead. We now send the AG-UI form.',
  },
  {
    job: 'A tool is running',
    verdict: 'different',
    why: 'AG-UI can send the tool call itself, with its name and arguments, and let the page decide how to show it. We build the status line on the server, so the page stays simple and the label lives with the tool. It now goes out as an AG-UI step.',
  },
  {
    job: 'A model step starts',
    verdict: 'same',
    why: 'AG-UI can name any step of a run. We use one: when the model starts a step we send Thinking, so the page never shows a stale tool line.',
  },
  {
    job: 'Progress a tool reports',
    verdict: 'same',
    why: 'AG-UI has a Custom event for data only your app understands. We use the custom stream of LangGraph, and turn what a tool reports into a status line.',
  },
  {
    job: 'Asking the user',
    verdict: 'different',
    why: 'AG-UI has a standard interrupt, including approve with edits. We pause the run with a LangGraph interrupt, send a form drawn by A2UI, and now send the interrupt itself too. The answer comes back as the next run resume.',
  },
  {
    job: 'Agent state on the page',
    verdict: 'adds',
    why: 'AG-UI can mirror the state of the agent to the page: one snapshot, then small changes. Ours stays on the server and the page sees only what we send. We have not needed it yet.',
  },
  {
    job: 'Reasoning and subagents',
    verdict: 'adds',
    why: 'AG-UI has events for the reasoning of the model and for subagents that start and finish. We send neither.',
  },
];

const pct = (pixels: number, of: number) => `${(pixels / of) * 100}%`;

/** Where row `i` sits over the picture, as CSS percentages of the picture. */
export function rowBox(i: number) {
  const top = FIRST_ROW_Y + i * (ROW_H + GAP);
  return {top: pct(top, HEIGHT), height: pct(ROW_H, HEIGHT), left: pct(PAD, WIDTH), width: pct(WIDTH - 2 * PAD, WIDTH)};
}

/** The row after moving `delta` rows from `row`; it stops at both ends instead of wrapping around. */
export function stepRow(row: number, delta: number, count = ROWS.length): number {
  return Math.min(count - 1, Math.max(0, row + delta));
}
