import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {StatusSteps} from './StatusSteps';
import {NO_STEPS} from './steps';

const html = (done: string[], current: string | null) => renderToStaticMarkup(<StatusSteps steps={{done, current}} />);

const escape = (text: string) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const li = (cls: string, text: string) => new RegExp(`<li class="step ${cls}"[^>]*>(<svg.*?</svg>)?<span>${escape(text)}</span></li>`);

describe('StatusSteps', () => {
  it('draws nothing when there are no steps', () => {
    expect(renderToStaticMarkup(<StatusSteps steps={NO_STEPS} />)).toBe('');
  });

  it('shows the current step on its own, as it did before', () => {
    const out = html([], 'Thinking…');
    expect(out).toContain('role="status"');
    expect(out).toMatch(li('now', 'Thinking…'));
    expect(out).not.toContain('step done');
  });

  it('lists the finished steps first, without their ellipsis, then the current one', () => {
    const out = html(['Thinking…', 'Reading the sales figures: Sajan…'], 'Putting the answer together…');
    expect(out.indexOf('Thinking<')).toBeGreaterThan(-1);
    expect(out).toMatch(li('done', 'Thinking'));
    expect(out).toMatch(li('done', 'Reading the sales figures: Sajan'));
    expect(out.indexOf('Reading the sales figures')).toBeLessThan(out.indexOf('Putting the answer together'));
    expect(out).toMatch(li('now', 'Putting the answer together…'));
  });

  it('is one live region, so a screen reader hears the changes without the whole list again', () => {
    expect(html(['A'], 'B').match(/role="status"/g)).toHaveLength(1);
  });
});

describe('StatusSteps: icons', () => {
  it('gives a step the icon of the kind it was said to be, and a dot when no kind is known', () => {
    const out = renderToStaticMarkup(<StatusSteps steps={{done: ['Reading the sales figures: Sajan…'], current: 'Another…'}} kinds={{'Reading the sales figures: Sajan…': 'tool'}} />);
    expect(out).toContain('data-icon="tool"');
    expect(out).toContain('data-icon="dot"');
  });
});
