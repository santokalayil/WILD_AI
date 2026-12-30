// What the agent did in one turn (its steps and its reasoning summary), as plain data kept in the chat, so the rules
// can be tested alone. The page keeps one `Work` per run, just above that run's answer, and it stays after the run.
//
// WHY every finished step is kept here, when the box at the bottom keeps four: that box is reset on every question,
// and this block stays in the chat as a record of the turn, so a long turn must not lose its first steps.

import {NO_REASONING, addReasoning, type Reasoning} from './reasoning';
import {NO_STEPS, PASSING, startStepKeeping, type Steps} from './steps';
import type {Item} from './transcript';

export interface Work {
  steps: Steps;
  reasoning: Reasoning;
  /** True from the start of the run until it ends. */
  running: boolean;
}

/** A run has just started: at once, before the agent's own lines arrive, the agent is "Thinking…". */
export function newWork(): Work {
  return {steps: startStepKeeping(NO_STEPS, 'Thinking…', Infinity), reasoning: NO_REASONING, running: true};
}

/** A line from the agent arrived. */
export function workStatus(work: Work, line: string): Work {
  return {...work, steps: startStepKeeping(work.steps, line, Infinity)};
}

/** A piece of the reasoning summary arrived. */
export function workReasoning(work: Work, id: string, piece: string): Work {
  return {...work, reasoning: addReasoning(work.reasoning, id, piece)};
}

/** The answer (or a widget) has started to arrive: whatever the agent was doing is done, so nothing pulses any more.
 *  A model-step line ("Thinking…") is not kept: it says nothing the user needs afterwards. */
export function settle(work: Work): Work {
  const {done, current} = work.steps;
  if (current === null) return work;
  return {...work, steps: {done: PASSING.has(current) ? done : [...done, current], current: null}};
}

/** The run is over. */
export function finishWork(work: Work): Work {
  return {...settle(work), running: false};
}

/** Is there anything to show once the run is over? */
export function hasContent(work: Work): boolean {
  return work.steps.done.length > 0 || work.reasoning.text !== '';
}

/** The one line a finished block folds to. */
export function workSummary(work: Work): string {
  const parts = ['Worked on this'];
  const n = work.steps.done.length;
  if (n > 0) parts.push(`${n} ${n === 1 ? 'step' : 'steps'}`);
  if (work.reasoning.text) parts.push('reasoning summary');
  return parts.join(' · ');
}

/** Change the newest work block in the chat (the run that is going on), and no other. */
export function updateLastWork(items: Item[], change: (work: Work) => Work): Item[] {
  const at = items.findLastIndex((item) => item.kind === 'work');
  if (at < 0) return items;
  const found = items[at] as Extract<Item, {kind: 'work'}>;
  return items.map((item, index) => (index === at ? {...found, work: change(found.work)} : item));
}

/**
 * A line or a piece of reasoning arrived while a run goes on. It goes into the block at the end of the chat. If words
 * or a widget came after that block, the work that follows them is a new block below them, and the block before is
 * finished: the chat then reads in the order things happened (steps, words, steps, words), and the words are not
 * pushed down by steps that came later.
 */
export function updateWork(items: Item[], change: (work: Work) => Work): Item[] {
  const at = items.findLastIndex((item) => item.kind === 'work');
  if (at < 0) return items;
  if (at === items.length - 1) return updateLastWork(items, change);
  const before = items.map((item, index) => (index === at && item.kind === 'work' ? {...item, work: finishWork(item.work)} : item));
  return [...before, {kind: 'work', work: change({steps: NO_STEPS, reasoning: NO_REASONING, running: true})}];
}
