// What the agent did in one turn (its steps and its reasoning summary), as plain data kept in the chat, so the rules
// can be tested alone. The page keeps one `Work` per run, just above that run's answer, and it stays after the run.
//
// WHY every finished step is kept here, when the box at the bottom keeps four: that box is reset on every question,
// and this block stays in the chat as a record of the turn, so a long turn must not lose its first steps.

import {MAX_CHARS, NO_REASONING, addReasoning, type Reasoning} from './reasoning';
import {NO_STEPS, PASSING, startStepKeeping, type Steps} from './steps';
import type {Item} from './transcript';

/** One block of reasoning summary and who wrote it (a sub-agent's name; none for the main agent). */
export interface Thought {
  id: string;
  speaker?: string;
  text: string;
}

/** How many reasoning blocks a turn keeps. A turn with several sub-agents has several; the oldest go first. */
export const MAX_THOUGHTS = 12;

export interface Work {
  steps: Steps;
  /** The newest reasoning block alone. It says whether there is anything to show; `thoughts` is what is shown. */
  reasoning: Reasoning;
  /** Every reasoning block of the turn, with who wrote it, in the order they began. */
  thoughts: Thought[];
  /** What kind of step a line is ("tool", "subagent", "model", "update"), by the line's words, for its icon. */
  kinds: Record<string, string>;
  /** True from the start of the run until it ends. */
  running: boolean;
}

/** A run has just started: at once, before the agent's own lines arrive, the agent is "Thinking…". */
export function newWork(): Work {
  return {steps: startStepKeeping(NO_STEPS, 'Thinking…', Infinity), reasoning: NO_REASONING, thoughts: [], kinds: {'Thinking…': 'model'}, running: true};
}

/** A line from the agent arrived. */
export function workStatus(work: Work, line: string, kind?: string): Work {
  const kinds = kind ? {...work.kinds, [line.trim()]: kind} : work.kinds;
  return {...work, steps: startStepKeeping(work.steps, line, Infinity), kinds};
}

/** A piece of the reasoning summary arrived. */
export function workReasoning(work: Work, id: string, piece: string, speaker?: string): Work {
  if (!piece) return work;
  // Blocks are told apart by id, because two writers can think at the same time and their pieces arrive mixed.
  const at = work.thoughts.findIndex((thought) => thought.id === id);
  const grown = at < 0 ? piece : work.thoughts[at].text + piece;
  const text = grown.length > MAX_CHARS ? grown.slice(-MAX_CHARS) : grown; // the newest words are kept
  const thought: Thought = speaker ? {id, speaker, text} : {id, text};
  const thoughts = at < 0 ? [...work.thoughts, thought] : work.thoughts.map((old, index) => (index === at ? thought : old));
  return {...work, reasoning: addReasoning(work.reasoning, id, piece), thoughts: thoughts.slice(-MAX_THOUGHTS)};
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
  return [...before, {kind: 'work', work: change({steps: NO_STEPS, reasoning: NO_REASONING, thoughts: [], kinds: {}, running: true})}];
}
