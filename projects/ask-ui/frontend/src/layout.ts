// Where the tabs sit on a wide screen. `auto` and `rail` put them in a strip at the left; `dock` keeps the bottom dock.
// Below 900 px the bottom dock is used whatever is chosen (see the "side rail" block in theme.css), so a phone never changes.
export const LAYOUTS = [
  {id: 'auto', name: 'Automatic (default)'},
  {id: 'rail', name: 'Side rail'},
  {id: 'dock', name: 'Bottom dock'},
] as const;

/** The layout the page opens with when none was asked for or chosen before. Change it here, and the label above. */
export const DEFAULT_LAYOUT = 'auto';

const KEY = 'ask-ui-layout';
const known = (id: string | null) => LAYOUTS.some((layout) => layout.id === id);

export function applyLayout(id: string): void {
  document.documentElement.dataset.layout = id;
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // storage can be switched off; the choice then lasts only until a reload
  }
}

/** ?layout= in the address wins, then the last choice, then the default layout. */
export function initialLayout(asked: string | null): string {
  if (known(asked)) return asked as string;
  try {
    const saved = localStorage.getItem(KEY);
    if (known(saved)) return saved as string;
  } catch {
    // as above
  }
  return DEFAULT_LAYOUT;
}

/** The layout the page has now. */
export function currentLayout(): string {
  const set = typeof document === 'undefined' ? undefined : document.documentElement.dataset.layout;
  return known(set ?? null) ? (set as string) : DEFAULT_LAYOUT;
}
