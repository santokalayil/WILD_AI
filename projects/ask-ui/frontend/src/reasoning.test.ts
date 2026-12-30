import {describe, expect, it} from 'vitest';
import {addReasoning, MAX_CHARS, NO_REASONING} from './reasoning';

describe('addReasoning', () => {
  it('starts empty', () => {
    expect(NO_REASONING).toEqual({id: null, text: ''});
  });

  it('adds the pieces of one block, in order', () => {
    const one = addReasoning(NO_REASONING, 'r1', 'Compare ');
    expect(addReasoning(one, 'r1', 'the months.')).toEqual({id: 'r1', text: 'Compare the months.'});
  });

  it('shows only the newest block: a block with another id replaces the one before', () => {
    const first = addReasoning(NO_REASONING, 'r1', 'before the tool');
    expect(addReasoning(first, 'r2', 'after the tool')).toEqual({id: 'r2', text: 'after the tool'});
  });

  it('ignores an empty piece', () => {
    const one = addReasoning(NO_REASONING, 'r1', 'a');
    expect(addReasoning(one, 'r1', '')).toBe(one);
  });

  it('keeps the newest words when a block grows past the limit', () => {
    const long = 'x'.repeat(MAX_CHARS) + 'END';
    const state = addReasoning(NO_REASONING, 'r1', long);
    expect(state.text.length).toBe(MAX_CHARS);
    expect(state.text.endsWith('END')).toBe(true);
  });
});
