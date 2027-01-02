import {Settings} from './Settings';
import type {Panel} from './shell/Shell';

/**
 * The places after Chat and How it works. Tasks and Files are only reserved for now (what each will do is still to be
 * planned); Settings is real. The classic page has no pickers, so it has none of them.
 */
export function extraPanels(theme: string): Panel[] {
  if (theme === 'classic') return [];
  return [
    ...['Tasks', 'Files'].map((label) => ({
      id: label.toLowerCase(),
      label,
      content: (
        <div className="soon">
          <h2>{label}</h2>
          <p>Coming soon.</p>
        </div>
      ),
    })),
    {id: 'settings', label: 'Settings', content: <Settings />},
  ];
}
