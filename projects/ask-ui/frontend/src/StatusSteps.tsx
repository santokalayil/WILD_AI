import {Icon} from './Icon';
import {iconFor} from './icons';
import {finishedLabel, type Steps} from './steps';

// What the agent is doing, near the message box: the finished steps and the current one pulsing, each with the icon of
// its kind (`kinds` says what kind a line is, by its words). One live region, so a screen reader announces what changes
// and not the whole list each time.
export function StatusSteps({steps, kinds = {}}: {steps: Steps; kinds?: Record<string, string>}) {
  if (steps.current === null && steps.done.length === 0) return null;
  return (
    <div className="steps" role="status">
      <ul>
        {steps.done.map((line, index) => (
          <li className="step done" key={`${index}-${line}`}>
            <Icon name={iconFor(kinds[line])} />
            <span>{finishedLabel(line)}</span>
          </li>
        ))}
        {steps.current !== null && (
          <li className="step now">
            <Icon name={iconFor(kinds[steps.current])} />
            <span>{steps.current}</span>
          </li>
        )}
      </ul>
    </div>
  );
}
