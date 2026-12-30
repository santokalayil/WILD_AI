// Which icon a step gets. Kept out of Icon.tsx so that file holds only the component.

export type IconName = 'tool' | 'subagent' | 'model' | 'update' | 'agent' | 'reasoning' | 'dot';

/** The icon for what the agent says a step is. A step with no kind, or a kind this page does not know, gets a dot. */
export function iconFor(kind: string | undefined): IconName {
  return kind === 'tool' || kind === 'subagent' || kind === 'model' || kind === 'update' ? kind : 'dot';
}
