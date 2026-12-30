// The model's reasoning summary, kept while the agent works so the page can show it.
//
// WHAT it is: a summary the provider writes of the model's reasoning, sent in pieces. It is not the raw chain of
// thought, and the page says so ("Reasoning summary"). It is not part of the transcript. WHY only the newest block:
// a turn can have one block before a tool call and another after it, and the earlier one is stale as soon as the
// tool has run. No React here on purpose, so the rules can be tested alone.

export interface Reasoning {
  /** The id of the block being shown, or null before the first piece. */
  id: string | null;
  text: string;
}

export const NO_REASONING: Reasoning = {id: null, text: ''};

/** A block is a few sentences; this only stops a runaway one from filling the page. The newest words are kept. */
export const MAX_CHARS = 1500;

/** A piece arrived: it continues the block with the same id, or starts a new block that replaces the old one. */
export function addReasoning(current: Reasoning, id: string, piece: string): Reasoning {
  if (!piece) return current;
  const text = id === current.id ? current.text + piece : piece;
  return {id, text: text.length > MAX_CHARS ? text.slice(-MAX_CHARS) : text};
}
