import {Icon} from './Icon';
import {iconFor} from './icons';
import {finishedLabel} from './steps';
import {labelOf, taskOf, type Runs} from './speakers';
import {hasContent, workSummary, type Work} from './work';

// What the agent did in one run, inside the chat just above its answer. Open and live while the agent works; folded to
// one line when the run is over, with everything still inside and one click away. The words that come from the model
// (the reasoning summary) go in as plain text: React escapes them. It says "summary" because that is what it is.
export function WorkBlock({work, runs}: {work: Work; runs: Runs}) {
  if (!work.running && !hasContent(work)) return null;
  const {done, current} = work.steps;
  return (
    <details className="work" open={work.running}>
      <summary>{work.running ? 'Working…' : workSummary(work)}</summary>
      <div className="steps" role={work.running ? 'status' : undefined}>
        <ul>
          {done.map((line, index) => (
            <li className="step done" key={`${index}-${line}`}>
              <Icon name={iconFor(work.kinds[line])} />
              <span>{finishedLabel(line)}</span>
            </li>
          ))}
          {current !== null && (
            <li className="step now">
              <Icon name={iconFor(work.kinds[current])} />
              <span>{current}</span>
            </li>
          )}
        </ul>
      </div>
      {work.thoughts.map((thought) => (
        <div className="work-reasoning" key={thought.id}>
          <span className="who">
            <Icon name="reasoning" /> {labelOf(runs, thought.run) ?? 'Agent'}
            {taskOf(runs, thought.run) && <span className="task" title={taskOf(runs, thought.run)}>{taskOf(runs, thought.run)}</span>} · Reasoning summary
          </span>
          <p>{thought.text}</p>
        </div>
      ))}
    </details>
  );
}
