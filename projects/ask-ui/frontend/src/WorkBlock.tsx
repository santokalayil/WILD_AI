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
      {work.calls.length > 0 && (
        <ul className="calls">
          {work.calls.map((call) => {
            const who = labelOf(runs, call.run);
            return (
              <li key={call.id}>
                <details className="call">
                  <summary>
                    <Icon name={iconFor(call.name === 'task' ? 'subagent' : 'tool')} />
                    <span className="call-name">{call.name}</span>
                    {who && <span className="call-who">{who}</span>}
                  </summary>
                  <div className="call-args">
                    <span className="call-label">Arguments</span>
                    <pre>{call.args}</pre>
                  </div>
                  {call.result !== undefined && (
                    <div className="call-result">
                      <span className="call-label">Result</span>
                      <pre>{call.result}</pre>
                    </div>
                  )}
                </details>
              </li>
            );
          })}
        </ul>
      )}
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
