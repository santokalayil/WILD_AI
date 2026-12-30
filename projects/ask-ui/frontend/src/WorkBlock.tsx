import {finishedLabel} from './steps';
import {hasContent, workSummary, type Work} from './work';

// What the agent did in one run, inside the chat just above its answer. Open and live while the agent works; folded to
// one line when the run is over, with everything still inside and one click away. The words that come from the model
// (the reasoning summary) go in as plain text: React escapes them. It says "summary" because that is what it is.
export function WorkBlock({work}: {work: Work}) {
  if (!work.running && !hasContent(work)) return null;
  const {done, current} = work.steps;
  return (
    <details className="work" open={work.running}>
      <summary>{work.running ? 'Working…' : workSummary(work)}</summary>
      <div className="steps" role={work.running ? 'status' : undefined}>
        <ul>
          {done.map((line, index) => (
            <li className="step done" key={`${index}-${line}`}>
              {finishedLabel(line)}
            </li>
          ))}
          {current !== null && <li className="step now">{current}</li>}
        </ul>
      </div>
      {work.reasoning.text && (
        <div className="work-reasoning">
          <span>Reasoning summary</span>
          <p>{work.reasoning.text}</p>
        </div>
      )}
    </details>
  );
}
