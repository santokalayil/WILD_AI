// The steps the agent reports while it works ("Thinking…", "Reading the sales figures: Sajan…"), kept as a short
// list: the finished ones stay on screen with a tick and only the current one pulses.
//
// WHY a list and not one line that is replaced: most steps are over in a few milliseconds (a lookup tool runs in
// well under a second, and the "Found 6 months…" line is on screen for about 4 ms), while the two model steps take
// seconds. With one line, "Thinking…" was on screen for most of the wait and the real steps flashed by. A list
// shows that they happened. No React here on purpose, so the rules can be tested alone.

export interface Steps {
  /** The finished steps, oldest first, at most MAX_DONE. */
  done: string[];
  /** The step in progress, or null when the agent has said nothing yet. */
  current: string | null;
}

export const NO_STEPS: Steps = {done: [], current: null};

/** How many finished steps stay on screen. A long turn with many tools must not fill the page. */
export const MAX_DONE = 4;

/**
 * The agent's own words for "a model step is running": the wait for the model, not something it did. They flash
 * while they last and are never kept in the finished list, because a tick for "Thinking" at the top of every
 * list says nothing the user needs, and only the tool steps are worth keeping. The page and the agent share
 * these words by agreement (ask-agent's stream.py has them as THINKING and AFTER_TOOLS); if the agent changes
 * them, the worst that happens is that they show up as ticked lines.
 */
export const PASSING: ReadonlySet<string> = new Set(['Thinking…', 'Putting the answer together…']);

/**
 * The agent says "label…" and then, when it knows who or what it is for, "label: detail…". That is the same step
 * said again with more words, not a new step. (A model that sends the tool's name and all its arguments in one
 * burst makes the two arrive in the same millisecond.) The colon is required so that two tools whose names start
 * the same way are not taken for one.
 */
function refines(current: string, next: string): boolean {
  return next.startsWith(`${current.replace(/…$/, '')}:`);
}

/** A line from the agent arrived: it ends the current step and starts the next one. At most MAX_DONE are kept. */
export function startStep(steps: Steps, line: string): Steps {
  return startStepKeeping(steps, line, MAX_DONE);
}

/** The same, keeping `limit` finished steps. The work block in the chat keeps all of them (Infinity). It is a
 *  separate function, not a third parameter of `startStep`, because `reduce` passes the index as the third one. */
export function startStepKeeping(steps: Steps, line: string, limit: number): Steps {
  const next = line.trim();
  if (!next || next === steps.current) return steps; // the page and the agent both say "Thinking…" at the start
  if (steps.current === null || refines(steps.current, next)) return {done: steps.done, current: next};
  if (PASSING.has(steps.current)) return {done: steps.done, current: next}; // a model-step line is dropped, not kept
  return {done: [...steps.done, steps.current].slice(-limit), current: next};
}

/** A finished step reads as a fact, so it loses the ellipsis that means "still going". */
export function finishedLabel(line: string): string {
  return line.replace(/…$/, '');
}
