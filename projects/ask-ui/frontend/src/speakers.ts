// Who is speaking, when the agent runs the same sub-agent more than once. Every run has its own id and the name of the
// agent it runs, so two parallel runs of "sales-analyst" are two runs with one name. The page numbers them
// ("sales-analyst #1", "#2") so the reader can tell which message and which reasoning belongs to which run.
//
// WHY the page does it, and not the agent: the agent does not know a run will be repeated until the second one starts, and
// the name in the AG-UI start event is the agent's definition, shared by every run of it. The page sees all runs of a turn.

export type Runs = ReadonlyMap<string, {name: string; turn: number; task?: string}>;

export const NO_RUNS: Runs = new Map();

/** A run has started in this turn. The first name (and question) a run was announced with is kept. Returns a new map. */
export function addRun(runs: Runs, run: string, name: string, turn: number, task?: string): Runs {
  if (runs.has(run)) return runs;
  return new Map([...runs, [run, task ? {name, turn, task} : {name, turn}]]);
}

/** What the run was asked, as the agent wrote it: the line that tells two runs of one sub-agent apart. None if unknown. */
export function taskOf(runs: Runs, run?: string): string | undefined {
  return run === undefined ? undefined : runs.get(run)?.task;
}

/**
 * The name to show for a run: the agent's name, with "#n" (in the order the runs began) only when another run of the
 * same name started in the same turn. None for the main agent (it has no run) and for a run nobody announced.
 */
export function labelOf(runs: Runs, run?: string): string | undefined {
  if (run === undefined) return undefined;
  const found = runs.get(run);
  if (!found) return undefined;
  const same = [...runs].filter(([, other]) => other.name === found.name && other.turn === found.turn);
  if (same.length < 2) return found.name;
  return `${found.name} #${same.findIndex(([id]) => id === run) + 1}`;
}
