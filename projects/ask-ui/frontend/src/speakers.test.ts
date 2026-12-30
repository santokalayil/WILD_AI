import {describe, expect, it} from 'vitest';

import {NO_RUNS, addRun, labelOf, taskOf} from './speakers';

describe('labelOf', () => {
  it('has no label for the main agent, which has no run, nor for a run it was never told about', () => {
    expect(labelOf(NO_RUNS, undefined)).toBeUndefined();
    expect(labelOf(NO_RUNS, 'ghost')).toBeUndefined();
  });

  it('is the name of the sub-agent when it ran once in the turn', () => {
    const runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1);
    expect(labelOf(runs, 'r1')).toBe('sales-analyst');
  });

  it('numbers runs that share a name in the same turn, in the order they began', () => {
    let runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1);
    runs = addRun(runs, 'r2', 'sales-analyst', 1);
    expect(labelOf(runs, 'r1')).toBe('sales-analyst #1');
    expect(labelOf(runs, 'r2')).toBe('sales-analyst #2');
  });

  it('numbers the first run only once a second one starts, so an earlier message gets its number then', () => {
    const first = addRun(NO_RUNS, 'r1', 'sales-analyst', 1);
    expect(labelOf(first, 'r1')).toBe('sales-analyst');
    expect(labelOf(addRun(first, 'r2', 'sales-analyst', 1), 'r1')).toBe('sales-analyst #1');
  });

  it('does not number different names together', () => {
    let runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1);
    runs = addRun(runs, 'r2', 'researcher', 1);
    expect(labelOf(runs, 'r1')).toBe('sales-analyst');
    expect(labelOf(runs, 'r2')).toBe('researcher');
  });

  it('counts again from one in the next turn, and leaves the earlier turn as it was', () => {
    let runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1);
    runs = addRun(runs, 'r2', 'sales-analyst', 1);
    runs = addRun(runs, 'r3', 'sales-analyst', 2);
    expect(labelOf(runs, 'r3')).toBe('sales-analyst');
    expect(labelOf(runs, 'r2')).toBe('sales-analyst #2');
  });

  it('keeps the first name if the same run is announced again', () => {
    const runs = addRun(addRun(NO_RUNS, 'r1', 'sales-analyst', 1), 'r1', 'other', 1);
    expect(labelOf(runs, 'r1')).toBe('sales-analyst');
  });
});

describe('taskOf', () => {
  it('is what the run was asked, when it was announced with a question', () => {
    const runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1, 'Sajan');
    expect(taskOf(runs, 'r1')).toBe('Sajan');
  });

  it('is nothing for the main agent, for a run never announced, and for a run announced without a question', () => {
    const runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1);
    expect(taskOf(runs, undefined)).toBeUndefined();
    expect(taskOf(runs, 'ghost')).toBeUndefined();
    expect(taskOf(runs, 'r1')).toBeUndefined();
  });

  it('keeps each run its own question when two runs share a name', () => {
    let runs = addRun(NO_RUNS, 'r1', 'sales-analyst', 1, 'Sajan');
    runs = addRun(runs, 'r2', 'sales-analyst', 1, 'kunjumon');
    expect([taskOf(runs, 'r1'), taskOf(runs, 'r2')]).toEqual(['Sajan', 'kunjumon']);
  });

  it('keeps the first question if the same run is announced again', () => {
    const runs = addRun(addRun(NO_RUNS, 'r1', 'sales-analyst', 1, 'Sajan'), 'r1', 'sales-analyst', 1, 'other');
    expect(taskOf(runs, 'r1')).toBe('Sajan');
  });

  it('does not change the label', () => {
    expect(labelOf(addRun(NO_RUNS, 'r1', 'sales-analyst', 1, 'Sajan'), 'r1')).toBe('sales-analyst');
  });
});
