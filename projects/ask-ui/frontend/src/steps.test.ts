import {describe, expect, it} from 'vitest';
import {MAX_DONE, NO_STEPS, finishedLabel, startStep, type Steps} from './steps';

const run = (...lines: string[]): Steps => lines.reduce(startStep, NO_STEPS);

describe('the steps the agent reports while it works', () => {
  it('starts with nothing', () => {
    expect(NO_STEPS).toEqual({done: [], current: null});
  });

  it('shows the first line as the current step', () => {
    expect(run('Thinking…')).toEqual({done: [], current: 'Thinking…'});
  });

  it('moves the current step to the finished list when the next one starts', () => {
    expect(run('Thinking…', 'Reading the sales figures: Sajan…')).toEqual({
      done: ['Thinking…'],
      current: 'Reading the sales figures: Sajan…',
    });
  });

  it('keeps the steps in the order they ran, with the newest as the current one', () => {
    const steps = run('Thinking…', 'Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan', 'Putting the answer together…');
    expect(steps.done).toEqual(['Thinking…', 'Reading the sales figures: Sajan…', 'Found 6 months of sales for Sajan']);
    expect(steps.current).toBe('Putting the answer together…');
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
      done: ['Thinking…'],
      current: 'Reading the sales figures: Sajan…',
    });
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
