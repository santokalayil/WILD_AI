import {describe, expect, it} from 'vitest';
import {finishWork, hasContent, newWork, settle, updateLastWork, updateWork, workReasoning, workStatus, workSummary} from './work';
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

  it('keeps each reasoning block with who wrote it, in the order they began', () => {
    let work = newWork();
    work = workReasoning(work, 'r1', 'main thinks ');
    work = workReasoning(work, 'rx', 'analyst thinks ', 'sales-analyst');
    work = workReasoning(work, 'r1', 'more');
    work = workReasoning(work, 'rx', 'too', 'sales-analyst');
    expect(work.thoughts).toEqual([
      {id: 'r1', text: 'main thinks more'},
      {id: 'rx', speaker: 'sales-analyst', text: 'analyst thinks too'},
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
    expect(hasContent(finishWork(workReasoning(newWork(), 'r1', 'notes', 'sales-analyst')))).toBe(true);
  });
});
