// One headline number: a label, a big value and an optional small note under it.
type StatViewProps = {label: string; value: string | number; note?: string};

export function StatView({label, value, note}: StatViewProps) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {note ? <div className="stat-note">{note}</div> : null}
    </div>
  );
}
