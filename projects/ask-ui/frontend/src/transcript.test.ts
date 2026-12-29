import {describe, expect, it} from 'vitest';
import {appendDelta, type Item} from './transcript';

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
