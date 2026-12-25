import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {SurfaceFrame} from './SurfaceFrame';

const html = (answered: boolean) =>
  renderToStaticMarkup(
    <SurfaceFrame answered={answered}>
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
});
