import {describe, expect, it} from 'vitest';
import {MAX_DONE, NO_STEPS, PASSING, finishedLabel, startStep, startStepKeeping, type Steps} from './steps';

const run = (...lines: string[]): Steps => lines.reduce(startStep, NO_STEPS);

describe('the steps the agent reports while it works', () => {
  it('starts with nothing', () => {
    expect(NO_STEPS).toEqual({done: [], current: null});
  });

  it('shows the first line as the current step', () => {
    expect(run('Thinking…')).toEqual({done: [], current: 'Thinking…'});
  });

  it('moves the current step to the finished list when the next one starts', () => {
    expect(run('Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan')).toEqual({
      done: ['Reading the sales figures: Sajan…'],
      current: 'Found 6 months of sales for Sajan',
    });
  });

  it('keeps the tool steps in the order they ran, with the newest as the current one', () => {
    const steps = run('Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan', 'Drawing a chart: Sajan sales…');
    expect(steps.done).toEqual(['Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan']);
    expect(steps.current).toBe('Drawing a chart: Sajan sales…');
  });

  it('shows a model-step line while it lasts but never keeps it in the finished list', () => {
    // "Thinking…" only flashes: a tick for it at the top of every list says nothing the user needs
    expect(run('Thinking…')).toEqual({done: [], current: 'Thinking…'});
    expect(run('Thinking…', 'Reading the sales figures: Sajan…')).toEqual({done: [], current: 'Reading the sales figures: Sajan…'});
  });

  it('treats the step after a tool the same way, so only real tool steps are ticked', () => {
    const steps = run('Thinking…', 'Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan', 'Putting the answer together…', 'Drawing a chart…');
    expect(steps.done).toEqual(['Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan']);
    expect(steps.current).toBe('Drawing a chart…');
  });

  it('lets one model-step line replace another without keeping either', () => {
    expect(run('Thinking…', 'Putting the answer together…')).toEqual({done: [], current: 'Putting the answer together…'});
  });

  it('knows which lines are the agent\'s words for a running model step', () => {
    expect([...PASSING].sort()).toEqual(['Putting the answer together…', 'Thinking…']);
  });

  it('ignores the same line said again, so the page and the agent can both say "Thinking…"', () => {
    expect(run('Thinking…', 'Thinking…')).toEqual({done: [], current: 'Thinking…'});
  });

  it('ignores an empty line', () => {
    expect(run('Thinking…', '   ')).toEqual({done: [], current: 'Thinking…'});
  });

  it('treats a line with its detail added as the same step said again, not as a new one', () => {
    // the agent says "label…" and, a moment later, "label: detail…" (a model that sends the name and the
    // arguments in one burst makes them arrive in the same millisecond)
    expect(run('Thinking…', 'Reading the sales figures…', 'Reading the sales figures: Sajan…')).toEqual({
      done: [],
      current: 'Reading the sales figures: Sajan…',
    });
    expect(run('Reading the sales figures…', 'Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan').done).toEqual([
      'Reading the sales figures: Sajan…',
    ]);
  });

  it('does not mistake a different tool whose name starts the same way for the same step', () => {
    expect(run('Using tool…', 'Using tool_two…').done).toEqual(['Using tool…']);
  });

  it('keeps only the latest finished steps, so a long turn does not fill the screen', () => {
    const lines = Array.from({length: MAX_DONE + 3}, (_, i) => `Step ${i}`);
    const steps = run(...lines);
    expect(steps.done).toHaveLength(MAX_DONE);
    expect(steps.done.at(-1)).toBe(`Step ${MAX_DONE + 1}`);
    expect(steps.current).toBe(`Step ${MAX_DONE + 2}`);
  });

  it('does not change the object when nothing changed, so the page does not redraw', () => {
    const steps = run('Thinking…');
    expect(startStep(steps, 'Thinking…')).toBe(steps);
  });

  it('writes a finished step without its trailing ellipsis', () => {
    expect(finishedLabel('Thinking…')).toBe('Thinking');
    expect(finishedLabel('Found 6 months of sales for Sajan')).toBe('Found 6 months of sales for Sajan');
  });
});

describe('startStepKeeping', () => {
  it('keeps as many finished steps as it is told to, all of them with Infinity', () => {
    const lines = ['A: x…', 'B: x…', 'C: x…', 'D: x…', 'E: x…', 'F: x…', 'G: x…'];
    const all = lines.reduce((steps, line) => startStepKeeping(steps, line, Infinity), NO_STEPS);
    expect(all.done).toHaveLength(6);
    const two = lines.reduce((steps, line) => startStepKeeping(steps, line, 2), NO_STEPS);
    expect(two.done).toEqual(['E: x…', 'F: x…']);
  });
});
