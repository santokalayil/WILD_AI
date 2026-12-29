import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {Shell} from './Shell';

const html = () =>
  renderToStaticMarkup(<Shell panels={[
    {id: 'chat', label: 'Chat', content: <p>chat body</p>},
    {id: 'architecture', label: 'Architecture', content: <p>picture body</p>},
  ]} />);

describe('Shell', () => {
  it('shows a tab for every panel', () => {
    const out = html();
    expect(out).toContain('>Chat</button>');
    expect(out).toContain('>Architecture</button>');
  });

  it('keeps every panel in the page and hides all but the first', () => {
    const out = html();
    expect(out).toContain('chat body');
    expect(out).toContain('picture body');
    expect(out).toMatch(/id="panel-chat"(?![^>]*hidden)/);
    expect(out).toMatch(/id="panel-architecture"[^>]*hidden/);
  });

  it('selects the first tab at the start', () => {
    expect(html()).toMatch(/aria-selected="true"[^>]*>Chat</);
  });
});
