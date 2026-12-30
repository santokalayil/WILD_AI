import {finishedLabel, type Steps} from './steps';

// What the agent is doing, near the message box: the finished steps with a tick (drawn by the CSS) and the current
// one pulsing. One live region, so a screen reader announces what changes and not the whole list each time.
export function StatusSteps({steps}: {steps: Steps}) {
  if (steps.current === null && steps.done.length === 0) return null;
  return (
    <div className="steps" role="status">
      <ul>
        {steps.done.map((line, index) => (
          <li className="step done" key={`${index}-${line}`}>
            {finishedLabel(line)}
          </li>
        ))}
        {steps.current !== null && <li className="step now">{steps.current}</li>}
      </ul>
    </div>
  );
}
