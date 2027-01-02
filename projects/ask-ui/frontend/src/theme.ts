// The looks the user can pick. Each is a set of colours and shadows in theme.css; the page works the same in all.
export const THEMES = [
  {id: 'flat', name: 'Flat (default)'},
  {id: 'neu', name: 'Neumorphism'},
  {id: 'night', name: 'Night'},
  {id: 'glass', name: 'Glass'},
  {id: 'mono', name: 'Dark minimal'},
] as const;

/** The look the page opens with when none was asked for or chosen before. Change it here, and the label above. */
export const DEFAULT_THEME = 'flat';

const KEY = 'ask-ui-theme';
const known = (id: string | null) => THEMES.some((theme) => theme.id === id);

export function applyTheme(id: string): void {
  document.documentElement.dataset.theme = id;
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // storage can be switched off; the choice then lasts only until a reload
  }
}

/** ?theme= in the address wins, then the last choice, then the default look. */
export function initialTheme(asked: string | null): string {
  if (known(asked)) return asked as string;
  try {
    const saved = localStorage.getItem(KEY);
    if (known(saved)) return saved as string;
  } catch {
    // as above
  }
  return DEFAULT_THEME;
}
