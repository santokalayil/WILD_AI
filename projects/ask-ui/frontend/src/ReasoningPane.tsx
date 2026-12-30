import type {Reasoning} from './reasoning';

// The model's reasoning summary, near the status steps. Open while the agent works, so it can be read as it comes;
// closed when the run is over, with the text still one click away until the next question. The text goes in as
// plain text: it comes from a model, and React escapes it.
export function ReasoningPane({reasoning, busy}: {reasoning: Reasoning; busy: boolean}) {
  if (!reasoning.text) return null;
  return (
    <details className="reasoning" open={busy}>
      <summary>Reasoning summary</summary>
      <p>{reasoning.text}</p>
    </details>
  );
}
