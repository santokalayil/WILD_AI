import {describe, expect, it} from 'vitest';
import {MAX_CALLS, finishWork, hasCall, hasContent, newWork, setCallResult, settle, updateLastWork, updateWork, workCall, workReasoning, workStatus, workSummary} from './work';
import type {Item} from './transcript';

describe("a turn's work block", () => {
  it('starts running, at "Thinking…", with nothing finished', () => {
    const work = newWork();
    expect(work.running).toBe(true);
    expect(work.steps).toEqual({done: [], current: 'Thinking…'});
    expect(work.reasoning).toEqual({id: null, text: ''});
  });

  it('keeps every finished step, not only the last few, because the block stays in the chat', () => {
    let work = newWork();
    for (let n = 1; n <= 7; n++) work = workStatus(work, `Tool ${n}: x…`);
    expect(work.steps.done).toHaveLength(6);
    expect(work.steps.current).toBe('Tool 7: x…');
  });

  it('never keeps a model-step line ("Thinking…", "Putting the answer together…")', () => {
    let work = workStatus(newWork(), 'Reading the sales figures: Sajan…');
    work = workStatus(work, 'Putting the answer together…');
    work = finishWork(work);
    expect(work.steps.done).toEqual(['Reading the sales figures: Sajan…']);
    expect(work.steps.current).toBeNull();
  });

  it('settles when the answer arrives: the current tool step is done, the pulsing stops, the run goes on', () => {
    const work = settle(workStatus(newWork(), 'Drawing a chart: Sales…'));
    expect(work.steps).toEqual({done: ['Drawing a chart: Sales…'], current: null});
    expect(work.running).toBe(true);
  });

  it('finishes: not running, and the last tool step is kept', () => {
    const work = finishWork(workStatus(newWork(), 'Drawing a chart: Sales…'));
    expect(work.running).toBe(false);
    expect(work.steps.done).toEqual(['Drawing a chart: Sales…']);
  });

  it('keeps the newest reasoning block', () => {
    let work = workReasoning(newWork(), 'r1', 'before the tool');
    work = workReasoning(work, 'r2', 'after the tool');
    expect(work.reasoning).toEqual({id: 'r2', text: 'after the tool'});
  });

  it('has content only when a step was kept or reasoning arrived', () => {
    expect(hasContent(finishWork(newWork()))).toBe(false);
    expect(hasContent(finishWork(workStatus(newWork(), 'Reading the sales figures: Sajan…')))).toBe(true);
    expect(hasContent(finishWork(workReasoning(newWork(), 'r1', 'notes')))).toBe(true);
  });

  it('says what it holds in one line', () => {
    const one = finishWork(workStatus(newWork(), 'A: x…'));
    expect(workSummary(one)).toBe('Worked on this · 1 step');
    const two = finishWork(workReasoning(workStatus(workStatus(newWork(), 'A: x…'), 'B: y…'), 'r1', 'notes'));
    expect(workSummary(two)).toBe('Worked on this · 2 steps · reasoning summary');
    expect(workSummary(finishWork(workReasoning(newWork(), 'r1', 'notes')))).toBe('Worked on this · reasoning summary');
  });
});

describe('updateLastWork', () => {
  const block = (running: boolean): Item => ({kind: 'work', work: {...newWork(), running}});

  it('changes only the newest work block, so an earlier turn keeps what it had', () => {
    const items: Item[] = [block(false), {kind: 'user', text: 'again'}, block(true)];
    const next = updateLastWork(items, (work) => workStatus(work, 'Drawing a chart: Sales…'));
    expect((next[0] as any).work).toEqual((items[0] as any).work);
    expect((next[2] as any).work.steps.current).toBe('Drawing a chart: Sales…');
  });

  it('returns the same list when there is no work block', () => {
    const items: Item[] = [{kind: 'user', text: 'hi'}];
    expect(updateLastWork(items, (work) => work)).toBe(items);
  });
});

describe('updateWork: the chat reads in the order things happened', () => {
  const running = (): Item => ({kind: 'work', work: newWork()});
  const said: Item = {kind: 'agent', id: 'm1', text: 'Let me look.'};
  const line = (work: ReturnType<typeof newWork>) => workStatus(work, 'Reading the sales figures: Sajan…');

  it('puts a line into the block at the end of the chat, as updateLastWork does', () => {
    const items: Item[] = [{kind: 'user', text: 'hi'}, running()];
    const next = updateWork(items, line);
    expect(next).toHaveLength(2);
    expect((next[1] as any).work.steps.current).toBe('Reading the sales figures: Sajan…');
  });

  it('starts a new block below the words when a line comes after them, and the old block stops running', () => {
    const items: Item[] = [{kind: 'user', text: 'hi'}, running(), said];
    const next = updateWork(items, line);
    expect(next.map((item) => item.kind)).toEqual(['user', 'work', 'agent', 'work']);
    expect((next[1] as any).work.running).toBe(false);
    expect((next[3] as any).work.running).toBe(true);
    expect((next[3] as any).work.steps).toEqual({done: [], current: 'Reading the sales figures: Sajan…'});
    expect(next[2]).toBe(said);
  });

  it('does the same after a widget', () => {
    const items: Item[] = [running(), {kind: 'surface', id: 'chart-1'}];
    expect(updateWork(items, line).map((item) => item.kind)).toEqual(['work', 'surface', 'work']);
  });

  it('keeps filling the new block with the lines that follow', () => {
    let items: Item[] = [running(), said];
    items = updateWork(items, line);
    items = updateWork(items, (work) => workStatus(work, 'Adding up the sales: Sajan…'));
    expect(items.map((item) => item.kind)).toEqual(['work', 'agent', 'work']);
    expect((items[2] as any).work.steps.done).toEqual(['Reading the sales figures: Sajan…']);
    expect((items[2] as any).work.steps.current).toBe('Adding up the sales: Sajan…');
  });

  it('puts reasoning that comes after the words in the new block too', () => {
    const next = updateWork([running(), said], (work) => workReasoning(work, 'r1', 'notes'));
    expect((next[2] as any).work.reasoning.text).toBe('notes');
  });

  it('leaves an earlier turn alone: its block is not touched, only the newest turn grows a block', () => {
    const earlier = {kind: 'work', work: finishWork(workStatus(newWork(), 'Old step…'))} as Item;
    const next = updateWork([earlier, {kind: 'user', text: 'again'}, running()], line);
    expect(next[0]).toBe(earlier);
    expect(next).toHaveLength(3);
  });

  it('returns the same list when no turn is running a block', () => {
    const items: Item[] = [{kind: 'user', text: 'hi'}];
    expect(updateWork(items, line)).toBe(items);
  });
});

describe('what kind of step a line is, and who thought what', () => {
  it('knows the first line is a model step', () => {
    expect(newWork().kinds).toEqual({'Thinking…': 'model'});
  });

  it('remembers the kind of a line when the agent says it, and leaves it alone when it does not', () => {
    const work = workStatus(workStatus(newWork(), 'Reading the sales figures: Sajan…', 'tool'), 'Another line…');
    expect(work.kinds['Reading the sales figures: Sajan…']).toBe('tool');
    expect(work.kinds).not.toHaveProperty('Another line…');
  });

  it('keeps each reasoning block with the run that wrote it, in the order they began', () => {
    let work = newWork();
    work = workReasoning(work, 'r1', 'main thinks ');
    work = workReasoning(work, 'rx', 'analyst thinks ', 'r1');
    work = workReasoning(work, 'r1', 'more');
    work = workReasoning(work, 'rx', 'too', 'r1');
    expect(work.thoughts).toEqual([
      {id: 'r1', at: 0, order: 0, text: 'main thinks more'},
      {id: 'rx', at: 0, order: 1, run: 'r1', text: 'analyst thinks too'},
    ]);
  });

  it('keeps the newest words of a long block and the newest blocks of a long turn', () => {
    let work = workReasoning(newWork(), 'long', 'a'.repeat(2000) + 'END');
    expect(work.thoughts[0].text.length).toBe(1500);
    expect(work.thoughts[0].text.endsWith('END')).toBe(true);
    for (let n = 0; n < 20; n++) work = workReasoning(work, `r${n}`, `block ${n}`);
    expect(work.thoughts).toHaveLength(12);
    expect(work.thoughts.at(-1)?.text).toBe('block 19');
  });

  it('still says there is reasoning to show, as before', () => {
    expect(hasContent(finishWork(workReasoning(newWork(), 'r1', 'notes', 'r1')))).toBe(true);
  });
});

describe('the tool calls of a turn', () => {
  const sales = {id: 'c1', name: 'get_sales', args: '{"customer_name": "Sajan"}'};

  it('starts with none, and a call is added in the order it was made', () => {
    expect(newWork().calls).toEqual([]);
    const work = workCall(workCall(newWork(), sales), {id: 'c2', name: 'task', args: '{}', run: 'r1'});
    expect(work.calls.map((call) => call.id)).toEqual(['c1', 'c2']);
    expect(work.calls[1].run).toBe('r1');
  });

  it('counts as something to show, even when there are no steps or reasoning', () => {
    expect(hasContent(finishWork(newWork()))).toBe(false);
    expect(hasContent(finishWork(workCall(newWork(), sales)))).toBe(true);
  });

  it('is named in the one-line summary of a finished block', () => {
    const work = finishWork(workCall(workCall(newWork(), sales), {...sales, id: 'c2'}));
    expect(workSummary(work)).toContain('2 tool calls');
    expect(workSummary(finishWork(workCall(newWork(), sales)))).toContain('1 tool call');
  });

  it('keeps the newest calls when a turn makes very many', () => {
    let work = newWork();
    for (let n = 1; n <= MAX_CALLS + 5; n++) work = workCall(work, {id: `c${n}`, name: 't', args: '{}'});
    expect(work.calls).toHaveLength(MAX_CALLS);
    expect(work.calls[0].id).toBe('c6');
  });

  it('ignores a call it already has, which is how a resumed run repeats the question form', () => {
    const work = workCall(workCall(newWork(), sales), sales);
    expect(work.calls).toHaveLength(1);
  });

  it('puts what a tool gave back on its call, found by id in any block of the chat', () => {
    const first: Item = {kind: 'work', work: finishWork(workCall(newWork(), sales))};
    const second: Item = {kind: 'work', work: workCall(newWork(), {id: 'c2', name: 'task', args: '{}'})};
    const items = setCallResult([first, {kind: 'agent', text: 'hi'}, second], 'c1', 'Sajan: 120');
    expect((items[0] as Extract<Item, {kind: 'work'}>).work.calls[0].result).toBe('Sajan: 120');
    expect((items[2] as Extract<Item, {kind: 'work'}>).work.calls[0].result).toBeUndefined();
  });

  it('leaves the chat as it is when a result names a call it never saw', () => {
    const items: Item[] = [{kind: 'work', work: workCall(newWork(), sales)}];
    expect(setCallResult(items, 'nope', 'x')).toBe(items);
  });

  it('knows whether any block of the chat already has a call', () => {
    const items: Item[] = [{kind: 'user', text: 'q'}, {kind: 'work', work: workCall(newWork(), sales)}];
    expect(hasCall(items, 'c1')).toBe(true);
    expect(hasCall(items, 'c2')).toBe(false);
  });

  it('makes a new block below words that came after the last block, as steps do', () => {
    const items: Item[] = [{kind: 'work', work: newWork()}, {kind: 'agent', text: 'words'}];
    const next = updateWork(items, (work) => workCall(work, sales));
    expect(next).toHaveLength(3);
    expect((next[2] as Extract<Item, {kind: 'work'}>).work.calls).toHaveLength(1);
  });
});

// A reasoning block is drawn where it began among the steps, so the steps that come later go below it and it is not
// pushed to the bottom of the block. `at` is how many steps were already kept when the block began.
describe('where a reasoning block sits among the steps', () => {
  it('is first when it began before any step was kept (the model-step line is not a step)', () => {
    expect(workReasoning(newWork(), 'a', 'notes').thoughts[0].at).toBe(0);
  });

  it('is after the steps already finished', () => {
    let work = workStatus(newWork(), 'Asking a sub-agent: sales-analyst…');
    work = workStatus(work, 'Reading the sales figures: Sajan…');
    work = workStatus(work, 'Found 6 months of sales for Sajan…');
    expect(workReasoning(work, 'a', 'notes').thoughts[0].at).toBe(3);
  });

  it('counts the step that is running, because the block began after it started', () => {
    const work = workStatus(newWork(), 'Reading the sales figures: Sajan…');
    expect(work.steps.current).toBe('Reading the sales figures: Sajan…');
    expect(workReasoning(work, 'a', 'notes').thoughts[0].at).toBe(1);
  });

  it('does not count a model-step line that is running', () => {
    let work = workStatus(newWork(), 'Reading the sales figures: Sajan…');
    work = workStatus(work, 'Putting the answer together…');
    expect(workReasoning(work, 'a', 'notes').thoughts[0].at).toBe(1);
  });

  it('counts a step once, however many times its line is said with more words', () => {
    let work = workStatus(newWork(), 'Drawing a chart…');
    work = workStatus(work, 'Drawing a chart: Sales…');
    expect(workReasoning(work, 'a', 'notes').thoughts[0].at).toBe(1);
  });

  it('keeps its place when more words are added to it later', () => {
    let work = workReasoning(workStatus(newWork(), 'Reading…'), 'a', 'first ');
    work = workStatus(work, 'Found 6 months…');
    work = workReasoning(work, 'a', 'second');
    expect(work.thoughts[0]).toMatchObject({at: 1, text: 'first second'});
  });

  it('gives each block its own place, in the order they began', () => {
    let work = workReasoning(newWork(), 'a', 'one');
    work = workStatus(work, 'Reading…');
    work = workStatus(work, 'Found…');
    work = workReasoning(work, 'b', 'two');
    expect(work.thoughts.map((thought) => [thought.id, thought.at])).toEqual([['a', 0], ['b', 2]]);
  });

  it('is the same after the block finishes, since the current step becomes a finished one', () => {
    const work = finishWork(workReasoning(workStatus(newWork(), 'Reading…'), 'a', 'notes'));
    expect(work.thoughts[0].at).toBe(1);
    expect(work.steps.done).toEqual(['Reading…']);
  });
});

// A tool call is drawn where it arrived among the steps, like a reasoning block, so it is not pushed to the bottom by
// every step that comes later. `order` tells a call and a block that arrived at the same place which came first.
describe('where a tool call sits among the steps', () => {
  const call = (id: string) => ({id, name: 'get_sales', args: '{}'});

  it('is first when it arrived before any step was kept', () => {
    expect(workCall(newWork(), call('c1')).calls[0].at).toBe(0);
  });

  it('is after the steps already kept, counting the one that is running', () => {
    let work = workStatus(newWork(), 'Reading the sales figures: Sajan…');
    work = workStatus(work, 'Asking a sub-agent: sales-analyst…');
    expect(workCall(work, call('c1')).calls[0].at).toBe(2);
  });

  it('does not count a model-step line that is running', () => {
    let work = workStatus(newWork(), 'Reading…');
    work = workStatus(work, 'Putting the answer together…');
    expect(workCall(work, call('c1')).calls[0].at).toBe(1);
  });

  it('keeps its place when what it gave back arrives later', () => {
    let work = workCall(workStatus(newWork(), 'Reading…'), call('c1'));
    work = workStatus(work, 'Found 6 months…');
    const items: Item[] = setCallResult([{kind: 'work', work}], 'c1', 'ok');
    expect((items[0] as Extract<Item, {kind: 'work'}>).work.calls[0]).toMatchObject({at: 1, result: 'ok'});
  });

  it('numbers calls and blocks together, in the order they arrived', () => {
    let work = workCall(newWork(), call('c1'));
    work = workReasoning(work, 'a', 'notes');
    work = workCall(work, call('c2'));
    expect([work.calls[0].order, work.thoughts[0].order, work.calls[1].order]).toEqual([0, 1, 2]);
  });

  it('a call that is seen again keeps its first place and does not use up a number', () => {
    let work = workCall(newWork(), call('c1'));
    work = workCall(work, call('c1'));
    work = workReasoning(work, 'a', 'notes');
    expect(work.thoughts[0].order).toBe(1);
  });

  it('more words added to a block do not use up a number either', () => {
    let work = workReasoning(newWork(), 'a', 'one ');
    work = workReasoning(work, 'a', 'two');
    work = workCall(work, call('c1'));
    expect(work.calls[0].order).toBe(1);
  });
});
