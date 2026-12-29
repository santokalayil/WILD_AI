import {useState} from 'react';

import {ROWS, VERDICTS, VIEWS, rowBox, stepRow, type ViewId} from './compare';

// An explainer with three views, each a picture drawn by OpenPencil (see ask-diagrams). It does not know about the
// chat or the agent. On the side-by-side view each row can be chosen, with a button over it or with Back and Next,
// and the others are dimmed while a few plain words explain the chosen one.
type Props = {initialView?: ViewId; initialRow?: number};

export function AguiCompare({initialView = 'ours', initialRow = 0}: Props) {
  const [view, setView] = useState<ViewId>(initialView);
  const [row, setRow] = useState(initialRow);
  const current = VIEWS.find((v) => v.id === view) ?? VIEWS[0];
  const chosen = ROWS[row];

  return (
    <div className="agui">
      <div className="seg" role="group" aria-label="Choose a view">
        {VIEWS.map((v) => (
          <button type="button" key={v.id} aria-pressed={v.id === view} onClick={() => setView(v.id)}>
            {v.label}
          </button>
        ))}
      </div>
      <div className="stage">
        <img className="plain" src={current.src} alt={current.alt} />
        {view === 'compare' &&
          ROWS.map((r, i) => (
            <button
              type="button"
              key={r.job}
              className={i === row ? 'row-hit active' : 'row-hit'}
              aria-label={r.job}
              aria-pressed={i === row}
              style={rowBox(i)}
              onClick={() => setRow(i)}
            />
          ))}
      </div>
      {view === 'compare' ? (
        <div className="row-detail" aria-live="polite">
          <p className="row-count">
            Row {row + 1} of {ROWS.length}: <strong>{chosen.job}</strong>
            <span className={`verdict ${chosen.verdict}`}>{VERDICTS[chosen.verdict].label}</span>
          </p>
          <p>{chosen.why}</p>
          <div className="row-steps">
            <button type="button" disabled={row === 0} onClick={() => setRow(stepRow(row, -1))}>Back</button>
            <button type="button" disabled={row === ROWS.length - 1} onClick={() => setRow(stepRow(row, 1))}>Next</button>
          </div>
        </div>
      ) : (
        <p className="hint">{current.note}</p>
      )}
    </div>
  );
}
