import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {TabBar} from './Tabs';

const tabs = [
  {id: 'chat', label: 'Chat'},
  {id: 'architecture', label: 'Architecture'},
];

const html = (active: string) => renderToStaticMarkup(<TabBar tabs={tabs} active={active} onSelect={() => {}} />);

describe('TabBar', () => {
  it('shows every tab as a button inside a tablist', () => {
    const out = html('chat');
    expect(out).toContain('role="tablist"');
    expect(out).toContain('>Chat</button>');
    expect(out).toContain('>Architecture</button>');
  });

  it('marks only the active tab as selected', () => {
    const out = html('architecture');
    expect(out.match(/aria-selected="true"/g)).toHaveLength(1);
    expect(out).toMatch(/aria-selected="true"[^>]*>Architecture</);
    expect(out).toMatch(/aria-selected="false"[^>]*>Chat</);
  });

  it('points each tab at its panel', () => {
    expect(html('chat')).toContain('aria-controls="panel-architecture"');
  });
});
