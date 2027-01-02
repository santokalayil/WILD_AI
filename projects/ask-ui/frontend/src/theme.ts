// The looks the user can pick. Each is a set of colours and shadows in theme.css; the page works the same in all.
export const THEMES = [
  {id: 'neu', name: 'Neumorphism (default)'},
  {id: 'night', name: 'Night'},
  {id: 'glass', name: 'Glass'},
  {id: 'flat', name: 'Flat'},
  {id: 'mono', name: 'Dark minimal'},
] as const;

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

/** ?theme= in the address wins, then the last choice, then Neumorphism. */
export function initialTheme(asked: string | null): string {
  if (known(asked)) return asked as string;
  try {
    const saved = localStorage.getItem(KEY);
    if (known(saved)) return saved as string;
  } catch {
    // as above
  }
  return 'neu';
}
