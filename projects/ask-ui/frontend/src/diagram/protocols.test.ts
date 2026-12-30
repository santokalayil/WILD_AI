import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

import {HEIGHT, PROTOCOLS, REGION_IDS, REGIONS, WIDTH, regionBox} from './protocols';

const svg = readFileSync(new URL('../../public/diagrams/protocols.svg', import.meta.url), 'utf8');

describe('the protocols that the picture explains', () => {
  it('has an overview and the four protocols, each explained in plain words', () => {
    expect(PROTOCOLS.map((p) => p.id)).toEqual(['all', 'agui', 'a2ui', 'a2a', 'mcp']);
    PROTOCOLS.forEach((p) => {
      [p.connects, p.carries, p.useNote].forEach((text) => {
        expect(text.length).toBeGreaterThan(20);
        expect(text).not.toMatch(/['"&<>]/); // plain words: nothing that markup would rewrite
      });
    });
  });

  it('says for each protocol whether we use it: AG-UI and A2UI are used today, A2A and MCP are not', () => {
    expect(Object.fromEntries(PROTOCOLS.filter((p) => p.id !== 'all').map((p) => [p.id, p.used]))).toEqual({
      agui: true,
      a2ui: true,
      a2a: false,
      mcp: false,
    });
  });
});

describe('what we do with AG-UI', () => {
  const agui = PROTOCOLS.find((p) => p.id === 'agui')!;

  it('says we use it, with the official client and no CopilotKit', () => {
    expect(agui.useNote).toContain('@ag-ui/client');
    expect(agui.useNote).toMatch(/no CopilotKit/);
    expect(agui.useNote).not.toMatch(/own stream/);
  });

  it('says A2UI travels inside it, and the overview no longer says only A2UI is used', () => {
    expect(PROTOCOLS.find((p) => p.id === 'a2ui')!.useNote).toContain('ACTIVITY_SNAPSHOT');
    expect(PROTOCOLS.find((p) => p.id === 'all')!.useNote).not.toMatch(/Only A2UI/);
  });
});

describe('how A2UI travels inside each of the others', () => {
  const rides = PROTOCOLS.find((p) => p.id === 'a2ui')?.rides ?? [];

  it('names AG-UI, A2A and MCP, each with a plain sentence', () => {
    expect(rides.map((r) => r.on)).toEqual(['AG-UI', 'A2A', 'MCP']);
    rides.forEach((r) => {
      expect(r.how.length).toBeGreaterThan(40);
      expect(r.how).not.toMatch(/['"&<>]/);
    });
  });

  it('says the AG-UI route is an activity snapshot event, and that CopilotKit is not the only way', () => {
    const agui = rides.find((r) => r.on === 'AG-UI')!;
    expect(agui.how).toContain('ACTIVITY_SNAPSHOT');
    expect(agui.how).toMatch(/not the only/i);
    expect(agui.how).toContain('0.9');
  });

  it('is only on the A2UI row', () => {
    PROTOCOLS.filter((p) => p.id !== 'a2ui').forEach((p) => expect(p.rides).toBeUndefined());
  });
});

describe('where each protocol sits on the picture', () => {
  it('has a region for each protocol and none for the overview', () => {
    expect([...REGION_IDS].sort()).toEqual(['a2a', 'a2ui', 'agui', 'mcp']);
  });

  it('keeps every region inside the drawing and apart from the others', () => {
    REGION_IDS.forEach((id) => {
      const r = REGIONS[id];
      expect(r.x).toBeGreaterThanOrEqual(0);
      expect(r.y).toBeGreaterThanOrEqual(0);
      expect(r.x + r.w).toBeLessThanOrEqual(WIDTH);
      expect(r.y + r.h).toBeLessThanOrEqual(HEIGHT);
    });
    REGION_IDS.forEach((a) =>
      REGION_IDS.filter((b) => b > a).forEach((b) => {
        const p = REGIONS[a];
        const q = REGIONS[b];
        const apart = p.x + p.w <= q.x || q.x + q.w <= p.x || p.y + p.h <= q.y || q.y + q.h <= p.y;
        expect(apart, `${a} and ${b} overlap`).toBe(true);
      }),
    );
  });

  it('turns pixels of the drawing into percentages, so it still fits when the picture is scaled', () => {
    const box = regionBox('agui');
    expect(box.left).toBe(`${(REGIONS.agui.x / WIDTH) * 100}%`);
    expect(box.top).toBe(`${(REGIONS.agui.y / HEIGHT) * 100}%`);
    expect(box.width).toBe(`${(REGIONS.agui.w / WIDTH) * 100}%`);
    expect(box.height).toBe(`${(REGIONS.agui.h / HEIGHT) * 100}%`);
  });
});

// The drawing is made by OpenPencil from ask-diagrams/src/protocols.jsx. The numbers and words in the page must
// match it, or the spotlight lands on the wrong place.
describe('the checked-in drawing', () => {
  it('has the size the page assumes', () => {
    expect(svg).toContain(`width="${WIDTH}" height="${HEIGHT}" viewBox="0 0 ${WIDTH} ${HEIGHT}"`);
  });

  it('writes the name and the words of every protocol band', () => {
    const texts = [...svg.matchAll(/<text[^>]*>([\s\S]*?)<\/text>/g)].map((m) =>
      m[1].replace(/<\/tspan>\s*<tspan[^>]*>/g, ' ').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim(),
    );
    PROTOCOLS.filter((p) => p.id !== 'all').forEach((p) => {
      expect(texts).toContain(p.name);
      expect(texts).toContain(p.band);
    });
  });
});
