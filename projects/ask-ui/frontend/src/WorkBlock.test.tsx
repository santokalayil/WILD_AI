import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {WorkBlock} from './WorkBlock';
import {finishWork, newWork, workReasoning, workStatus} from './work';

const html = (work: ReturnType<typeof newWork>) => renderToStaticMarkup(<WorkBlock work={work} />);
const done = (...lines: string[]) => finishWork(lines.reduce((work, line) => workStatus(work, line), newWork())); // not `reduce(workStatus, …)`: reduce passes the index as a third argument

const escape = (text: string) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const li = (cls: string, text: string) => new RegExp(`<li class="step ${cls}"[^>]*>(<svg.*?</svg>)?<span>${escape(text)}</span></li>`);

describe('WorkBlock', () => {
  it('draws nothing for a finished turn that kept nothing', () => {
    expect(html(finishWork(newWork()))).toBe('');
  });

  it('is open and live while the agent works, with the steps so far', () => {
    const out = html(workStatus(newWork(), 'Reading the sales figures: Sajan…'));
    expect(out).toMatch(/<details[^>]* open=""/);
    expect(out).toContain('role="status"');
    expect(out).toContain('Working…');
    expect(out).toMatch(li('now', 'Reading the sales figures: Sajan…'));
  });

  it('folds to one line when the turn is over, and the steps are still inside', () => {
    const out = html(done('Reading the sales figures: Sajan…', 'Drawing a chart: Sales…'));
    expect(out).not.toMatch(/<details[^>]* open/);
    expect(out).not.toContain('role="status"');
    expect(out).toContain('Worked on this · 2 steps');
    expect(out).toMatch(li('done', 'Reading the sales figures: Sajan'));
    expect(out).toMatch(li('done', 'Drawing a chart: Sales'));
  });

  it('shows the reasoning summary, labelled as a summary, as plain text', () => {
    const out = html(finishWork(workReasoning(newWork(), 'r1', '<img src=x onerror=alert(1)> Compare.')));
    expect(out).toContain('Reasoning summary');
    expect(out).toContain('Worked on this · reasoning summary'); // the folded line names it too
    expect(out).not.toContain('<img');
    expect(out).toContain('&lt;img');
  });
});

describe('WorkBlock: icons and who thought what', () => {
  it('gives each step the icon of its kind, and a plain dot to a step with no kind', () => {
    let work = workStatus(newWork(), 'Reading the sales figures: Sajan…', 'tool');
    work = workStatus(work, 'Asking a sub-agent: sales-analyst…', 'subagent');
    work = workStatus(work, 'Found 6 months of sales', 'update');
    work = workStatus(work, 'A line with no kind…');
    const out = html(finishWork(work));
    for (const name of ['tool', 'subagent', 'update', 'dot']) expect(out).toContain(`data-icon="${name}"`);
  });

  it('shows each reasoning block under the name of who thought it, the main agent as "Agent"', () => {
    let work = workReasoning(newWork(), 'r1', 'main notes');
    work = workReasoning(work, 'rx', 'analyst notes', 'sales-analyst');
    const out = html(finishWork(work));
    expect(out).toMatch(/Agent[^<]*·[^<]*Reasoning summary/);
    expect(out).toMatch(/sales-analyst[^<]*·[^<]*Reasoning summary/);
    expect(out).toContain('main notes');
    expect(out).toContain('analyst notes');
    expect(out).toContain('data-icon="reasoning"');
  });

  it('shows a speaker name as plain text', () => {
    const out = html(finishWork(workReasoning(newWork(), 'rx', 'notes', '<b>bad</b>')));
    expect(out).not.toContain('<b>');
  });
});
