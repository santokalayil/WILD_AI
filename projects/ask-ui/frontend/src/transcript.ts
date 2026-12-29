// The chat transcript as plain data, so the way it grows while the agent is writing can be tested.

export type Item =
  | {kind: 'user'; text: string}
  | {kind: 'agent'; text: string; id?: string}
  | {kind: 'error'; text: string}
  | {kind: 'surface'; id: string};

/** Add a streamed piece to the agent message with this id, or start that message. Returns a new list. */
export function appendDelta(items: Item[], id: string, text: string): Item[] {
  const at = items.findLastIndex((item) => item.kind === 'agent' && item.id === id);
  if (at < 0) return [...items, {kind: 'agent', id, text}];
  const found = items[at] as Extract<Item, {kind: 'agent'}>;
  return items.map((item, index) => (index === at ? {...found, text: found.text + text} : item));
}
