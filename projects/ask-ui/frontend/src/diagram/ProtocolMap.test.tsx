import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {ProtocolMap} from './ProtocolMap';
import {PROTOCOLS} from './protocols';

const html = (props = {}) => renderToStaticMarkup(<ProtocolMap {...props} />);

describe('ProtocolMap', () => {
  it('has a button for the overview and each protocol, and starts on the overview', () => {
    const out = html();
    PROTOCOLS.forEach((p) => expect(out).toContain(`>${p.label}</button>`));
    expect(out).toMatch(/aria-pressed="true"[^>]*>Overview</);
    expect(out.match(/aria-pressed="true"/g)).toHaveLength(1);
  });

  it('shows one picture with a description for people who cannot see it', () => {
    const out = html();
    expect(out).toContain('src="/diagrams/protocols.svg"');
    const alt = out.match(/alt="([^"]*)"/)?.[1] ?? '';
    expect(alt.length).toBeGreaterThan(80);
    ['AG-UI', 'A2UI', 'A2A', 'MCP'].forEach((name) => expect(alt).toContain(name));
  });

  it('puts a clickable region over each protocol, and no spotlight on the overview', () => {
    const out = html();
    expect(out.match(/class="region-hit/g)).toHaveLength(4);
    expect(out).not.toContain('class="spot"');
  });

  it('spotlights the chosen protocol and explains it in plain words', () => {
    const out = html({initial: 'a2a'});
    expect(out.match(/class="spot"/g)).toHaveLength(1);
    const a2a = PROTOCOLS.find((p) => p.id === 'a2a')!;
    expect(out).toContain(a2a.connects);
    expect(out).toContain(a2a.carries);
    expect(out).toContain(a2a.useNote);
    expect(out).toMatch(/aria-pressed="true"[^>]*>A2A</);
  });

  it('says plainly whether we use the chosen protocol', () => {
    expect(html({initial: 'a2ui'})).toContain('class="use yes"');
    expect(html({initial: 'agui'})).toContain('class="use yes"');
    expect(html({initial: 'a2a'})).toContain('class="use no"');
    expect(html({initial: 'mcp'})).toContain('class="use no"');
  });

  it('for A2UI, lists how it travels inside AG-UI, A2A and MCP, and for the others lists nothing', () => {
    const out = html({initial: 'a2ui'});
    const a2ui = PROTOCOLS.find((p) => p.id === 'a2ui')!;
    expect(out).toContain('How it travels.');
    a2ui.rides!.forEach((r) => {
      expect(out).toContain(r.on);
      expect(out).toContain(r.how);
    });
    expect(html({initial: 'a2a'})).not.toContain('How it travels.');
    expect(html()).not.toContain('How it travels.');
  });

  it('on the overview, says they are not a chain', () => {
    expect(html()).toMatch(/not a chain/i);
  });
});
