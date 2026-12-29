import {useState, type ReactNode} from 'react';

import './shell.css';
import {TabBar} from './Tabs';

export type Panel = {id: string; label: string; content: ReactNode};

// Puts independent parts of the page behind tabs. It knows nothing about what a panel holds.
// Every panel stays mounted and only the inactive ones are hidden, so a panel keeps its state
// (a half-typed message, a running chat) while another tab is open.
export function Shell({panels}: {panels: readonly Panel[]}) {
  const [active, setActive] = useState(panels[0]?.id ?? '');
  return (
    <div className="shell">
      <nav className="shell-tabs">
        <TabBar tabs={panels} active={active} onSelect={setActive} />
      </nav>
      {panels.map((panel) => (
        <div
          className="shell-panel"
          key={panel.id}
          id={`panel-${panel.id}`}
          role="tabpanel"
          aria-labelledby={`tab-${panel.id}`}
          hidden={panel.id !== active}
        >
          {panel.content}
        </div>
      ))}
    </div>
  );
}
