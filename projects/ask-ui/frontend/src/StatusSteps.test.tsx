import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {StatusSteps} from './StatusSteps';
import {NO_STEPS} from './steps';

const html = (done: string[], current: string | null) => renderToStaticMarkup(<StatusSteps steps={{done, current}} />);

describe('StatusSteps', () => {
  it('draws nothing when there are no steps', () => {
    expect(renderToStaticMarkup(<StatusSteps steps={NO_STEPS} />)).toBe('');
  });

  it('shows the current step on its own, as it did before', () => {
    const out = html([], 'Thinking…');
    expect(out).toContain('role="status"');
    expect(out).toContain('<li class="step now">Thinking…</li>');
    expect(out).not.toContain('step done');
  });

  it('lists the finished steps first, without their ellipsis, then the current one', () => {
    const out = html(['Thinking…', 'Reading the sales figures: Sajan…'], 'Putting the answer together…');
    expect(out.indexOf('Thinking<')).toBeGreaterThan(-1);
    expect(out).toContain('<li class="step done">Thinking</li>');
    expect(out).toContain('<li class="step done">Reading the sales figures: Sajan</li>');
    expect(out.indexOf('Reading the sales figures')).toBeLessThan(out.indexOf('Putting the answer together'));
    expect(out).toContain('<li class="step now">Putting the answer together…</li>');
  });

  it('is one live region, so a screen reader hears the changes without the whole list again', () => {
    expect(html(['A'], 'B').match(/role="status"/g)).toHaveLength(1);
  });
});
