export type Tab = {id: string; label: string};

type Props = {
  tabs: readonly Tab[];
  active: string;
  onSelect: (id: string) => void;
};

// Each tab points at a panel with the id "panel-<tab id>"; the page keeps every panel
// mounted and hides the inactive ones, so the chat does not lose its place.
export function TabBar({tabs, active, onSelect}: Props) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((tab) => (
        <button
          type="button"
          role="tab"
          key={tab.id}
          id={`tab-${tab.id}`}
          aria-selected={tab.id === active}
          aria-controls={`panel-${tab.id}`}
          className={tab.id === active ? 'tab active' : 'tab'}
          onClick={() => onSelect(tab.id)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}
