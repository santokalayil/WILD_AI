import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {ReasoningPane} from './ReasoningPane';
import {NO_REASONING} from './reasoning';

const html = (text: string, busy: boolean) => renderToStaticMarkup(<ReasoningPane reasoning={{id: 'r1', text}} busy={busy} />);

describe('ReasoningPane', () => {
  it('draws nothing when there is no reasoning', () => {
    expect(renderToStaticMarkup(<ReasoningPane reasoning={NO_REASONING} busy />)).toBe('');
  });

  it('calls it a summary, because that is what the model returns, not its raw thinking', () => {
    expect(html('Compare the months.', true)).toContain('Reasoning summary');
  });

  it('is open while the agent works, so it can be read live', () => {
    const out = html('Compare the months.', true);
    expect(out).toContain('<details');
    expect(out).toMatch(/<details[^>]* open=""/);
    expect(out).toContain('Compare the months.');
  });

  it('is closed once the run is over, and the text stays one click away', () => {
    const out = html('Compare the months.', false);
    expect(out).not.toMatch(/<details[^>]* open/);
    expect(out).toContain('Compare the months.');
  });

  it('shows the words as plain text, never as markup', () => {
    const out = html('<img src=x onerror=alert(1)>', true);
    expect(out).not.toContain('<img');
    expect(out).toContain('&lt;img');
  });
});
