import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {SurfaceFrame} from './SurfaceFrame';

const html = (answered: boolean, delay?: number) =>
  renderToStaticMarkup(
    <SurfaceFrame answered={answered} delay={delay}>
      <button>Continue</button>
    </SurfaceFrame>,
  );

describe('SurfaceFrame', () => {
  it('leaves an open form alone', () => {
    const out = html(false);
    expect(out).toContain('class="surface"');
    expect(out).not.toContain('inert');
    expect(out).not.toContain('answered');
  });

  it('makes an answered form inert and marks it for the fade', () => {
    const out = html(true);
    expect(out).toContain('inert=""');
    expect(out).toContain('class="surface answered"');
    expect(out).toContain('<button>Continue</button>');
  });

  it('passes a reveal delay to the CSS and marks the frame for the fade-in', () => {
    const out = html(false, 250);
    expect(out).toContain('style="--reveal-delay:250ms"');
    expect(out).toContain('class="surface reveal"');
  });

  it('fades in with no wait when the delay is 0', () => {
    const out = html(false, 0);
    expect(out).toContain('class="surface reveal"');
    expect(out).not.toContain('style');
  });

  it('does not fade at all when there is no delay at all (the setting is off)', () => {
    const out = html(false);
    expect(out).not.toContain('reveal');
    expect(out).not.toContain('style');
  });
});
