// The chat transcript as plain data, so the way it grows while the agent is writing can be tested.

import type {Work} from './work';

export type Item =
  | {kind: 'user'; text: string}
  | {kind: 'agent'; text: string; id?: string; speaker?: string} // `speaker`: the sub-agent that wrote it; none for the main agent
  | {kind: 'error'; text: string}
  | {kind: 'surface'; id: string; delay?: number} // `delay`: ms to wait before showing it, see nextReveal
  | {kind: 'work'; work: Work}; // what the agent did in one run: its steps and reasoning, just above that run's answer

/** Add a streamed piece to the agent message with this id, or start that message. Returns a new list. */
export function appendDelta(items: Item[], id: string, text: string, speaker?: string): Item[] {
  const at = items.findLastIndex((item) => item.kind === 'agent' && item.id === id);
  if (at < 0) return [...items, speaker ? {kind: 'agent', id, text, speaker} : {kind: 'agent', id, text}];
  const found = items[at] as Extract<Item, {kind: 'agent'}>;
  return items.map((item, index) => (index === at ? {...found, text: found.text + text} : item));
}

/** How far apart widgets are shown when several arrive together. */
export const REVEAL_STEP_MS = 250;

/**
 * Widgets that arrive in the same moment (say, three charts asked for in one turn) are already all there, so
 * showing them at once looks like a jump. This spaces their reveal out, one step apart. It is only for the
 * eye: nothing is held back from the user, and a widget that arrives later than the step shows at once.
 * `freeAt` is the time the last reveal is finished; start with 0.
 */
export function nextReveal(freeAt: number, now: number, step = REVEAL_STEP_MS): {delay: number; freeAt: number} {
  const delay = Math.max(0, freeAt - now);
  return {delay, freeAt: now + delay + step};
}
