import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {Icon} from './Icon';
import {iconFor} from './icons';

describe('Icon', () => {
  it('is a small svg that a screen reader skips, because the words beside it say the same', () => {
    const out = renderToStaticMarkup(<Icon name="tool" />);
    expect(out).toMatch(/^<svg /);
    expect(out).toContain('data-icon="tool"');
    expect(out).toContain('aria-hidden="true"');
  });

  it('has its own picture for each kind of step and for the agent and its reasoning', () => {
    const shapes = (['tool', 'subagent', 'model', 'update', 'agent', 'reasoning', 'dot'] as const).map((name) => renderToStaticMarkup(<Icon name={name} />));
    expect(new Set(shapes).size).toBe(7);
  });
});

describe('iconFor', () => {
  it('picks the icon for what the agent says a step is', () => {
    expect(iconFor('tool')).toBe('tool');
    expect(iconFor('subagent')).toBe('subagent');
    expect(iconFor('model')).toBe('model');
    expect(iconFor('update')).toBe('update');
  });

  it('uses a plain dot for a step with no kind, or one it does not know', () => {
    expect(iconFor(undefined)).toBe('dot');
    expect(iconFor('something new')).toBe('dot');
  });
});
