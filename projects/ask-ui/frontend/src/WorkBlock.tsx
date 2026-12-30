import type {ReactNode} from 'react';
import {Icon} from './Icon';
import {iconFor} from './icons';
import {finishedLabel} from './steps';
import {labelOf, taskOf, type Runs} from './speakers';
import {hasContent, workSummary, type Call, type Thought, type Work} from './work';

// What the agent did in one run, inside the chat just above its answer. Open and live while the agent works; folded to
// one line when the run is over, with everything still inside and one click away. The words that come from the model
// (the reasoning summary) go in as plain text: React escapes them. It says "summary" because that is what it is.
//
// WHY the reasoning and the tool calls sit among the steps and not under them: each is drawn where it began (`at` is how
// many steps were kept by then). When they were all drawn under all the steps, one that arrived after two steps was
// pushed down by every step that came later, and the order on screen was not the order things happened. `order` breaks
// a tie between a call and a block that arrived at the same place; calls with nothing between them share one list.
export function WorkBlock({work, runs}: {work: Work; runs: Runs}) {
  if (!work.running && !hasContent(work)) return null;
  const {done, current} = work.steps;
  const lines = [...done.map((line, index) => ({line, index, now: false})), ...(current !== null ? [{line: current, index: done.length, now: true}] : [])];

  const timeline: ReactNode[] = [];
  let from = 0;
  const stepsUpTo = (to: number) => {
    if (to <= from) return;
    timeline.push(
      <div className="steps" role={work.running ? 'status' : undefined} key={`steps-${from}`}>
        <ul>
          {lines.slice(from, to).map(({line, index, now}) => (
            <li className={now ? 'step now' : 'step done'} key={`${index}-${line}`}>
              <Icon name={iconFor(work.kinds[line])} />
              <span>{now ? line : finishedLabel(line)}</span>
            </li>
          ))}
        </ul>
      </div>,
    );
    from = to;
  };
  let group: Call[] = [];
  const callsSoFar = () => {
    if (group.length === 0) return;
    timeline.push(<CallList calls={group} runs={runs} key={`calls-${group[0].id}`} />);
    group = [];
  };
  const extras = [
    ...work.thoughts.map((thought) => ({at: thought.at, order: thought.order, thought})),
    ...work.calls.map((call) => ({at: call.at, order: call.order, call})),
  ].sort((a, b) => a.at - b.at || a.order - b.order);
  for (const extra of extras) {
    const to = Math.min(extra.at, lines.length);
    if (to > from) {
      callsSoFar(); // a step comes between, so the calls before it are a list of their own
      stepsUpTo(to);
    }
    if ('call' in extra) {
      group.push(extra.call);
    } else {
      callsSoFar();
      timeline.push(<ThoughtView thought={extra.thought} runs={runs} running={work.running} key={`thought-${extra.thought.id}`} />);
    }
  }
  callsSoFar();
  stepsUpTo(lines.length);

  return (
    <details className="work" open={work.running}>
      <summary>{work.running ? 'Working…' : workSummary(work)}</summary>
      {timeline}
    </details>
  );
}

// Tool calls that arrived with no step between them: one folded row each. The arguments and the result are the agent's
// own words and data, shown as plain text.
function CallList({calls, runs}: {calls: Call[]; runs: Runs}) {
  return (
    <ul className="calls">
      {calls.map((call) => {
        const who = labelOf(runs, call.run) ?? 'Agent'; // the main agent, as in its reasoning box
        return (
          <li key={call.id}>
            <details className="call">
              <summary>
                <Icon name={iconFor(call.name === 'task' ? 'subagent' : 'tool')} />
                <span className="call-name">{call.name}</span>
                <span className="call-who">{who}</span>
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
  );
}

// One reasoning block with its own fold: open while the run goes on, so it can be read live, and folded when the run ends,
// because a summary can run to a long paragraph. The label is the line that stays; one click opens the words.
function ThoughtView({thought, runs, running}: {thought: Thought; runs: Runs; running: boolean}) {
  const task = taskOf(runs, thought.run);
  return (
    <details className="work-reasoning" open={running}>
      <summary>
        <span className="who">
          <Icon name="reasoning" /> {labelOf(runs, thought.run) ?? 'Agent'}
          {task && (
            <span className="task" title={task}>
              {task}
            </span>
          )}{' '}
          · Reasoning summary
        </span>
      </summary>
      <p>{thought.text}</p>
    </details>
  );
}
