import {useState} from 'react';

import {applyLayout, currentLayout, LAYOUTS} from './layout';
import {applyTheme, DEFAULT_THEME, THEMES} from './theme';

// The page's own settings, kept in the browser like the look always was. The look applies at every width; the layout
// only changes wide screens (the rule is in theme.css), so the hint says so.
export function Settings() {
  const [theme, setTheme] = useState(() => (typeof document === 'undefined' ? DEFAULT_THEME : document.documentElement.dataset.theme) ?? DEFAULT_THEME);
  const [layout, setLayout] = useState(currentLayout);
  return (
    <div className="settings">
      <h2>Settings</h2>
      <label className="setting">
        Look
        <select
          value={theme}
          onChange={(event) => {
            applyTheme(event.target.value);
            setTheme(event.target.value);
          }}
        >
          {THEMES.map(({id, name}) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <label className="setting">
        Layout
        <select
          value={layout}
          onChange={(event) => {
            applyLayout(event.target.value);
            setLayout(event.target.value);
          }}
        >
          {LAYOUTS.map(({id, name}) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
        <span className="setting-hint">
          On screens 900 px wide and up, Automatic and Side rail put the tabs in a strip at the left. Narrower screens always use the bottom dock.
        </span>
      </label>
    </div>
  );
}
