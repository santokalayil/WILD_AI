// What the agent did in one turn (its steps and its reasoning summary), as plain data kept in the chat, so the rules
// can be tested alone. The page keeps one `Work` per run, just above that run's answer, and it stays after the run.
//
// WHY every finished step is kept here, when the box at the bottom keeps four: that box is reset on every question,
// and this block stays in the chat as a record of the turn, so a long turn must not lose its first steps.

import {MAX_CHARS, NO_REASONING, addReasoning, type Reasoning} from './reasoning';
import {NO_STEPS, PASSING, startStepKeeping, type Steps} from './steps';
import type {Item} from './transcript';

/** One block of reasoning summary and who wrote it (a sub-agent run; none for the main agent). */
export interface Thought {
  id: string;
  /** How many steps were kept when this block began: the block is drawn after that many, so later steps go below it. */
  at: number;
  /** Its number among the turn's blocks and calls, in arrival order: it settles which comes first at the same place. */
  order: number;
  run?: string;
  text: string;
}

/** How many reasoning blocks a turn keeps. A turn with several sub-agents has several; the oldest go first. */
export const MAX_THOUGHTS = 12;

/** One tool call of the turn: the tool, its arguments as text, the sub-agent run that made it (none: the main agent), and
 *  what it gave back once it has. They are the agent's own words about its work, kept as plain text. */
export interface Call {
  id: string;
  name: string;
  args: string;
  /** How many steps were kept when the call arrived: it is drawn after that many, like a reasoning block. */
  at: number;
  /** Its number among the turn's blocks and calls, in arrival order (see `Thought.order`). */
  order: number;
  run?: string;
  result?: string;
}

/** How many tool calls a turn keeps; the oldest go first. */
export const MAX_CALLS = 30;

export interface Work {
  steps: Steps;
  /** The newest reasoning block alone. It says whether there is anything to show; `thoughts` is what is shown. */
  reasoning: Reasoning;
  /** Every reasoning block of the turn, with who wrote it, in the order they began. */
  thoughts: Thought[];
  /** Every tool call of the turn, in the order they were made. */
  calls: Call[];
  /** What kind of step a line is ("tool", "subagent", "model", "update"), by the line's words, for its icon. */
  kinds: Record<string, string>;
  /** The number the next call or reasoning block gets. Both are numbered from this one counter, so they sort together. */
  seq: number;
  /** True from the start of the run until it ends. */
  running: boolean;
}

/** A run has just started: at once, before the agent's own lines arrive, the agent is "Thinking…". */
export function newWork(): Work {
  return {steps: startStepKeeping(NO_STEPS, 'Thinking…', Infinity), reasoning: NO_REASONING, thoughts: [], calls: [], kinds: {'Thinking…': 'model'}, seq: 0, running: true};
}

/** A line from the agent arrived. */
export function workStatus(work: Work, line: string, kind?: string): Work {
  const kinds = kind ? {...work.kinds, [line.trim()]: kind} : work.kinds;
  return {...work, steps: startStepKeeping(work.steps, line, Infinity), kinds};
}

/** How many steps of the list are kept lines: the finished ones, and the running one unless it is a model-step line. */
function keptSteps({done, current}: Steps): number {
  return done.length + (current !== null && !PASSING.has(current) ? 1 : 0);
}

/** A piece of the reasoning summary arrived. A block's place among the steps is fixed when it begins. */
export function workReasoning(work: Work, id: string, piece: string, run?: string): Work {
  if (!piece) return work;
  // Blocks are told apart by id, because two writers can think at the same time and their pieces arrive mixed.
  const found = work.thoughts.findIndex((thought) => thought.id === id);
  const grown = found < 0 ? piece : work.thoughts[found].text + piece;
  const text = grown.length > MAX_CHARS ? grown.slice(-MAX_CHARS) : grown; // the newest words are kept
  const at = found < 0 ? keptSteps(work.steps) : work.thoughts[found].at; // a block keeps the place where it began
  const order = found < 0 ? work.seq : work.thoughts[found].order; // only a new block uses up a number
  const thought: Thought = run ? {id, at, order, run, text} : {id, at, order, text};
  const thoughts = found < 0 ? [...work.thoughts, thought] : work.thoughts.map((old, index) => (index === found ? thought : old));
  return {...work, seq: found < 0 ? work.seq + 1 : work.seq, reasoning: addReasoning(work.reasoning, id, piece), thoughts: thoughts.slice(-MAX_THOUGHTS)};
}

/** A tool call arrived. One this block already has (the same id) is not added twice. Like a reasoning block, a call is
 *  drawn where it arrived among the steps, so the steps that come later go below it and it is not pushed to the bottom. */
export function workCall(work: Work, call: Omit<Call, 'at' | 'order'>): Work {
  if (work.calls.some((known) => known.id === call.id)) return work;
  const placed: Call = {...call, at: keptSteps(work.steps), order: work.seq};
  return {...work, seq: work.seq + 1, calls: [...work.calls, placed].slice(-MAX_CALLS)};
}

/** Does any block of the chat already hold the call with this id? A paused run that resumes reports its question's call again. */
export function hasCall(items: Item[], id: string): boolean {
  return items.some((item) => item.kind === 'work' && item.work.calls.some((call) => call.id === id));
}

/** Put what a tool gave back on its call, wherever in the chat that call is. Returns the same list if there is no such call. */
export function setCallResult(items: Item[], id: string, content: string): Item[] {
  const at = items.findLastIndex((item) => item.kind === 'work' && item.work.calls.some((call) => call.id === id));
  if (at < 0) return items;
  const found = items[at] as Extract<Item, {kind: 'work'}>;
  const calls = found.work.calls.map((call) => (call.id === id ? {...call, result: content} : call));
  return items.map((item, index) => (index === at ? {...found, work: {...found.work, calls}} : item));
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
  return work.steps.done.length > 0 || work.reasoning.text !== '' || work.calls.length > 0;
}

/** The one line a finished block folds to. */
export function workSummary(work: Work): string {
  const parts = ['Worked on this'];
  const n = work.steps.done.length;
  if (n > 0) parts.push(`${n} ${n === 1 ? 'step' : 'steps'}`);
  const calls = work.calls.length;
  if (calls > 0) parts.push(`${calls} ${calls === 1 ? 'tool call' : 'tool calls'}`);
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
  return [...before, {kind: 'work', work: change({steps: NO_STEPS, reasoning: NO_REASONING, thoughts: [], calls: [], kinds: {}, seq: 0, running: true})}];
}
