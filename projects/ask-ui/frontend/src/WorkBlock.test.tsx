import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {WorkBlock} from './WorkBlock';
import {NO_RUNS, addRun, type Runs} from './speakers';
import {finishWork, newWork, workCall, workReasoning, workStatus} from './work';

const html = (work: ReturnType<typeof newWork>, runs: Runs = NO_RUNS) => renderToStaticMarkup(<WorkBlock work={work} runs={runs} />);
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
    work = workReasoning(work, 'rx', 'analyst notes', 'r1');
    const out = html(finishWork(work), addRun(NO_RUNS, 'r1', 'sales-analyst', 1));
    expect(out).toMatch(/Agent[^<]*·[^<]*Reasoning summary/);
    expect(out).toMatch(/sales-analyst[^<]*·[^<]*Reasoning summary/);
    expect(out).toContain('main notes');
    expect(out).toContain('analyst notes');
    expect(out).toContain('data-icon="reasoning"');
  });

  it('shows a speaker name as plain text', () => {
    const out = html(finishWork(workReasoning(newWork(), 'rx', 'notes', 'r1')), addRun(NO_RUNS, 'r1', '<b>bad</b>', 1));
    expect(out).not.toContain('<b>');
  });

  it('numbers two runs of the same sub-agent in the labels of their reasoning', () => {
    let work = workReasoning(newWork(), 'a', 'first notes', 'r1');
    work = workReasoning(work, 'b', 'second notes', 'r2');
    const runs = addRun(addRun(NO_RUNS, 'r1', 'sales-analyst', 1), 'r2', 'sales-analyst', 1);
    const out = html(finishWork(work), runs);
    expect(out).toContain('sales-analyst #1');
    expect(out).toContain('sales-analyst #2');
  });

  it('calls a run it was never told about "Agent"', () => {
    expect(html(finishWork(workReasoning(newWork(), 'x', 'notes', 'ghost')))).toMatch(/Agent[^<]*·[^<]*Reasoning summary/);
  });

  it('shows what each run was asked next to its name in the reasoning', () => {
    let work = workReasoning(newWork(), 'a', 'first notes', 'r1');
    work = workReasoning(work, 'b', 'second notes', 'r2');
    let runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1, 'Sajan');
    runs = addRun(runs, 'r2', 'sales-analyst', 1, 'kunjumon');
    const out = html(finishWork(work), runs);
    expect(out).toMatch(/sales-analyst #1[\s\S]*Sajan/);
    expect(out).toMatch(/sales-analyst #2[\s\S]*kunjumon/);
  });

  it('writes the question as plain text', () => {
    const out = html(finishWork(workReasoning(newWork(), 'a', 'notes', 'r1')), addRun(NO_RUNS, 'r1', 'x', 1, '<b>bad</b>'));
    expect(out).not.toContain('<b>');
  });

  it('lists each tool call with its name, arguments and result as plain text', () => {
    const work = finishWork(workCall(newWork(), {id: 'c1', name: 'get_sales', args: '{"customer_name": "Sajan"}', result: 'Sajan: 120, 90'}));
    const out = html(work);
    expect(out).toContain('get_sales');
    expect(out).toContain('customer_name');
    expect(out).toContain('Sajan: 120, 90');
    expect(out).toMatch(/class="calls"/);
  });

  it('shows no list when there are no calls', () => {
    expect(html(finishWork(workStatus(newWork(), 'Reading…')))).not.toContain('class="calls"');
  });

  it('shows no result part for a call that has none yet', () => {
    const out = html(workCall(newWork(), {id: 'c1', name: 'get_sales', args: '{}'}));
    expect(out).toContain('get_sales');
    expect(out).not.toContain('class="call-result"');
  });

  it('writes the arguments and the result as text, so a tool cannot inject markup', () => {
    const out = html(finishWork(workCall(newWork(), {id: 'c1', name: '<i>x</i>', args: '<img src=x onerror=alert(1)>', result: '<script>alert(1)</script>'})));
    expect(out).not.toContain('<img');
    expect(out).not.toContain('<script');
    expect(out).not.toContain('<i>x');
  });

  it('says which run made a call, with the number when the name is shared', () => {
    let work = workCall(newWork(), {id: 'a', name: 'get_sales', args: '{}', run: 'r1'});
    work = workCall(work, {id: 'b', name: 'get_sales', args: '{}', run: 'r2'});
    let runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1);
    runs = addRun(runs, 'r2', 'sales-analyst', 1);
    const out = html(finishWork(work), runs);
    expect(out).toContain('sales-analyst #1');
    expect(out).toContain('sales-analyst #2');
  });

  // Who made a call is always shown, so two rows named get_sales (one by the main agent, one by a sub-agent) can be told apart.
  it('labels a call of the main agent "Agent", the same name its reasoning has', () => {
    expect(html(finishWork(workCall(newWork(), {id: 'a', name: 'get_sales', args: '{}'})))).toMatch(/class="call-who">Agent</);
  });

  it('labels a call of a run it was never told about "Agent" too', () => {
    expect(html(finishWork(workCall(newWork(), {id: 'a', name: 'get_sales', args: '{}', run: 'ghost'})))).toMatch(/class="call-who">Agent</);
  });

  it('uses the sub-agent icon for the task tool and the tool icon for the rest', () => {
    const task = html(finishWork(workCall(newWork(), {id: 'a', name: 'task', args: '{}'})));
    const other = html(finishWork(workCall(newWork(), {id: 'a', name: 'get_sales', args: '{}'})));
    expect(task).toContain('data-icon="subagent"');
    expect(other).toContain('data-icon="tool"');
  });

  // The reasoning is drawn where it began among the steps. Steps that come after it go below it.
  const position = (out: string, text: string) => out.indexOf(text);

  it('draws a reasoning block between the steps it came between, not under all of them', () => {
    let work = workStatus(workStatus(newWork(), 'Asking a sub-agent: sales-analyst…'), 'Reading the sales figures: Sajan…');
    work = workReasoning(work, 'a', 'THE-NOTES');
    work = workStatus(work, 'Found 6 months of sales for Sajan…');
    work = workStatus(work, 'Reading the sales figures: kunjumon…');
    const out = html(work);
    expect(position(out, 'Reading the sales figures: Sajan')).toBeLessThan(position(out, 'THE-NOTES'));
    expect(position(out, 'THE-NOTES')).toBeLessThan(position(out, 'Found 6 months of sales for Sajan'));
    expect(position(out, 'THE-NOTES')).toBeLessThan(position(out, 'Reading the sales figures: kunjumon'));
  });

  it('keeps a step that is running below a reasoning block that began before it', () => {
    let work = workReasoning(workStatus(newWork(), 'Reading…'), 'a', 'THE-NOTES');
    work = workStatus(work, 'Found 6 months…');
    const out = html(work);
    expect(position(out, 'THE-NOTES')).toBeLessThan(position(out, 'Found 6 months…'));
    expect(position(out, 'Reading')).toBeLessThan(position(out, 'THE-NOTES'));
  });

  it('draws a block that began before any step above all of them', () => {
    let work = workReasoning(newWork(), 'a', 'THE-NOTES');
    work = workStatus(work, 'Reading…');
    expect(position(html(work), 'THE-NOTES')).toBeLessThan(position(html(work), 'Reading…'));
  });

  it('draws a block that began after the last step below all of them', () => {
    const work = workReasoning(workStatus(workStatus(newWork(), 'One…'), 'Two…'), 'a', 'THE-NOTES');
    const out = html(work);
    expect(position(out, 'Two…')).toBeLessThan(position(out, 'THE-NOTES'));
  });

  it('draws two blocks that began together in the order they began', () => {
    let work = workReasoning(newWork(), 'a', 'FIRST-NOTES');
    work = workReasoning(work, 'b', 'SECOND-NOTES');
    const out = html(work);
    expect(position(out, 'FIRST-NOTES')).toBeLessThan(position(out, 'SECOND-NOTES'));
  });

  it('draws the same order once the run is over', () => {
    let work = workReasoning(workStatus(newWork(), 'One…'), 'a', 'THE-NOTES');
    work = finishWork(workStatus(work, 'Two…'));
    const out = html(work);
    expect(position(out, 'One')).toBeLessThan(position(out, 'THE-NOTES'));
    expect(position(out, 'THE-NOTES')).toBeLessThan(position(out, 'Two'));
  });

  it('still lists every step and every block, and the tool calls below them', () => {
    let work = workCall(workReasoning(workStatus(newWork(), 'One…'), 'a', 'THE-NOTES'), {id: 'c1', name: 'get_sales', args: '{}'});
    work = finishWork(workStatus(work, 'Two…'));
    const out = html(work);
    expect(out.match(/class="step done"/g)).toHaveLength(2);
    expect(out.match(/class="work-reasoning"/g)).toHaveLength(1);
    expect(position(out, 'THE-NOTES')).toBeLessThan(position(out, 'class="calls"'));
  });

  // Each reasoning block folds on its own: open while the agent works, so it can be read live, and folded when the run
  // ends, so a long paragraph does not fill the block. The label stays on one line and one click opens it.
  const thoughtTag = (out: string) => out.match(/<details class="work-reasoning"[^>]*>/)?.[0] ?? '';

  it('keeps each reasoning block open while the run goes on', () => {
    const out = html(workReasoning(newWork(), 'a', 'LONG-NOTES'));
    expect(thoughtTag(out)).toContain('open');
  });

  it('folds each reasoning block when the run is over', () => {
    const out = html(finishWork(workReasoning(newWork(), 'a', 'LONG-NOTES')));
    expect(thoughtTag(out)).not.toBe('');
    expect(thoughtTag(out)).not.toContain('open');
  });

  it('puts the label on the line that stays and the words inside the fold', () => {
    const out = html(finishWork(workReasoning(newWork(), 'a', 'LONG-NOTES')));
    const [line, words] = out.split('</summary>').slice(-2);
    expect(line).toContain('Reasoning summary');
    expect(line).not.toContain('LONG-NOTES');
    expect(words).toContain('LONG-NOTES');
  });

  it('still has the words in the page when folded, so one click shows them', () => {
    expect(html(finishWork(workReasoning(newWork(), 'a', 'LONG-NOTES')))).toContain('LONG-NOTES');
  });

  it('folds every block on its own, not all together', () => {
    let work = workReasoning(newWork(), 'a', 'ONE');
    work = workReasoning(work, 'b', 'TWO');
    expect(html(finishWork(work)).match(/<details class="work-reasoning"/g)).toHaveLength(2);
  });

  // Tool calls are drawn where they arrived among the steps and the reasoning, not in one list under all of them.
  const callAt = (name: string, id: string) => ({id, name, args: '{}'});

  it('draws a call between the steps it came between, not under all of them', () => {
    let work = workStatus(workStatus(newWork(), 'Asking a sub-agent: sales-analyst…'), 'Reading the sales figures: Sajan…');
    work = workCall(work, callAt('CALL-ONE', 'c1'));
    work = workStatus(work, 'Found 6 months of sales for Sajan…');
    const out = html(work);
    expect(position(out, 'Reading the sales figures: Sajan')).toBeLessThan(position(out, 'CALL-ONE'));
    expect(position(out, 'CALL-ONE')).toBeLessThan(position(out, 'Found 6 months of sales for Sajan'));
  });

  it('puts calls and reasoning that arrived at the same place in the order they arrived', () => {
    let work = workStatus(newWork(), 'Reading…');
    work = workCall(work, callAt('CALL-ONE', 'c1'));
    work = workReasoning(work, 'a', 'THE-NOTES');
    work = workCall(work, callAt('CALL-TWO', 'c2'));
    const out = html(work);
    expect(position(out, 'CALL-ONE')).toBeLessThan(position(out, 'THE-NOTES'));
    expect(position(out, 'THE-NOTES')).toBeLessThan(position(out, 'CALL-TWO'));
  });

  it('draws calls with nothing between them as one list', () => {
    let work = workStatus(newWork(), 'Reading…');
    work = workCall(workCall(work, callAt('CALL-ONE', 'c1')), callAt('CALL-TWO', 'c2'));
    expect(html(work).match(/class="calls"/g)).toHaveLength(1);
  });

  it('draws calls with a step between them as two lists', () => {
    let work = workCall(workStatus(newWork(), 'Reading…'), callAt('CALL-ONE', 'c1'));
    work = workCall(workStatus(work, 'Found…'), callAt('CALL-TWO', 'c2'));
    expect(html(work).match(/class="calls"/g)).toHaveLength(2);
  });

  it('draws a call that arrived before any step above all of them', () => {
    const work = workStatus(workCall(newWork(), callAt('CALL-ONE', 'c1')), 'Reading…');
    expect(position(html(work), 'CALL-ONE')).toBeLessThan(position(html(work), 'Reading…'));
  });

  it('draws a call that arrived after the last step below all of them', () => {
    const work = workCall(workStatus(workStatus(newWork(), 'One…'), 'Two…'), callAt('CALL-ONE', 'c1'));
    expect(position(html(work), 'Two…')).toBeLessThan(position(html(work), 'CALL-ONE'));
  });

  it('shows the result of a call in the place the call was drawn', () => {
    let work = workStatus(newWork(), 'Reading…');
    work = workCall(work, {...callAt('CALL-ONE', 'c1'), result: 'THE-RESULT'});
    work = workStatus(work, 'Found…');
    const out = html(work);
    expect(position(out, 'CALL-ONE')).toBeLessThan(position(out, 'THE-RESULT'));
    expect(position(out, 'THE-RESULT')).toBeLessThan(position(out, 'Found…'));
  });
});
