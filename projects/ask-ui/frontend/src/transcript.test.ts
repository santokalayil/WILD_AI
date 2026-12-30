import {describe, expect, it} from 'vitest';
import {appendDelta, nextReveal, type Item} from './transcript';

describe('appendDelta', () => {
  it('starts an agent message with the first piece', () => {
    expect(appendDelta([], 'm1', 'Hel')).toEqual([{kind: 'agent', id: 'm1', text: 'Hel'}]);
  });

  it('adds later pieces with the same id to the same message', () => {
    const items = appendDelta(appendDelta([], 'm1', 'Hel'), 'm1', 'lo');
    expect(items).toEqual([{kind: 'agent', id: 'm1', text: 'Hello'}]);
  });

  it('starts a new message for a new id and leaves the earlier one alone', () => {
    const items = appendDelta(appendDelta([], 'm1', 'One.'), 'm2', 'Two.');
    expect(items.map((item) => (item.kind === 'agent' ? item.text : ''))).toEqual(['One.', 'Two.']);
  });

  it('finds its message even when a widget was drawn after it', () => {
    const start: Item[] = [
      {kind: 'agent', id: 'm1', text: 'Here is '},
      {kind: 'surface', id: 'chart-1'},
    ];
    const items = appendDelta(start, 'm1', 'the chart.');
    expect(items[0]).toEqual({kind: 'agent', id: 'm1', text: 'Here is the chart.'});
    expect(items).toHaveLength(2);
  });

  it('does not change the list it was given', () => {
    const start: Item[] = [{kind: 'agent', id: 'm1', text: 'a'}];
    appendDelta(start, 'm1', 'b');
    expect(start).toEqual([{kind: 'agent', id: 'm1', text: 'a'}]);
  });
});

describe('nextReveal', () => {
  it('shows a lone widget straight away', () => {
    expect(nextReveal(0, 1000, 250)).toEqual({delay: 0, freeAt: 1250});
  });

  it('shows widgets that arrive together one after another, a step apart', () => {
    const first = nextReveal(0, 1000, 250);
    const second = nextReveal(first.freeAt, 1001, 250);
    const third = nextReveal(second.freeAt, 1002, 250);
    expect([first.delay, second.delay, third.delay]).toEqual([0, 249, 498]);
  });

  it('does not make a later widget wait for ones that were shown long ago', () => {
    const first = nextReveal(0, 1000, 250);
    expect(nextReveal(first.freeAt, 9000, 250).delay).toBe(0);
  });
});

describe('appendDelta with a speaker', () => {
  it('marks the message with who wrote it, and keeps the mark as more pieces arrive', () => {
    const items = appendDelta(appendDelta([], 'x', 'Sajan ', 'sales-analyst'), 'x', 'peaked.', 'sales-analyst');
    expect(items).toEqual([{kind: 'agent', id: 'x', text: 'Sajan peaked.', speaker: 'sales-analyst'}]);
  });

  it('leaves the speaker off a message of the main agent', () => {
    expect(appendDelta([], 'm1', 'Hi')[0]).not.toHaveProperty('speaker');
  });

  it('keeps two writers\' messages apart even when their pieces arrive mixed', () => {
    let items = appendDelta([], 'a', 'one ');
    items = appendDelta(items, 'x', 'uno ', 'sales-analyst');
    items = appendDelta(items, 'a', 'two');
    items = appendDelta(items, 'x', 'dos', 'sales-analyst');
    expect(items).toEqual([
      {kind: 'agent', id: 'a', text: 'one two'},
      {kind: 'agent', id: 'x', text: 'uno dos', speaker: 'sales-analyst'},
    ]);
  });
});
