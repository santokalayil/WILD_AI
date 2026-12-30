import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {WorkBlock} from './WorkBlock';
import {finishWork, newWork, workReasoning, workStatus} from './work';

const html = (work: ReturnType<typeof newWork>) => renderToStaticMarkup(<WorkBlock work={work} />);
const done = (...lines: string[]) => finishWork(lines.reduce(workStatus, newWork()));

describe('WorkBlock', () => {
  it('draws nothing for a finished turn that kept nothing', () => {
    expect(html(finishWork(newWork()))).toBe('');
  });

  it('is open and live while the agent works, with the steps so far', () => {
    const out = html(workStatus(newWork(), 'Reading the sales figures: Sajan…'));
    expect(out).toMatch(/<details[^>]* open=""/);
    expect(out).toContain('role="status"');
    expect(out).toContain('Working…');
    expect(out).toContain('<li class="step now">Reading the sales figures: Sajan…</li>');
  });

  it('folds to one line when the turn is over, and the steps are still inside', () => {
    const out = html(done('Reading the sales figures: Sajan…', 'Drawing a chart: Sales…'));
    expect(out).not.toMatch(/<details[^>]* open/);
    expect(out).not.toContain('role="status"');
    expect(out).toContain('Worked on this · 2 steps');
    expect(out).toContain('<li class="step done">Reading the sales figures: Sajan</li>');
    expect(out).toContain('<li class="step done">Drawing a chart: Sales</li>');
  });

  it('shows the reasoning summary, labelled as a summary, as plain text', () => {
    const out = html(finishWork(workReasoning(newWork(), 'r1', '<img src=x onerror=alert(1)> Compare.')));
    expect(out).toContain('Reasoning summary');
    expect(out).toContain('Worked on this · reasoning summary'); // the folded line names it too
    expect(out).not.toContain('<img');
    expect(out).toContain('&lt;img');
  });
});
