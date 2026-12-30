import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {DiagramView} from './DiagramView';

const html = () => renderToStaticMarkup(<DiagramView />);

describe('DiagramView', () => {
  it('shows the architecture picture from the built file', () => {
    expect(html()).toContain('src="/diagrams/architecture.svg"');
  });

  it('shows the step-by-step picture after the architecture one', () => {
    const out = html();
    expect(out).toContain('src="/diagrams/turn.svg"');
    expect(out.indexOf('/diagrams/architecture.svg')).toBeLessThan(out.indexOf('/diagrams/turn.svg'));
  });

  it('describes each picture for people who cannot see it', () => {
    const alts = [...html().matchAll(/alt="([^"]*)"/g)].map((m) => m[1]);
    expect(alts).toHaveLength(5); // the third is the first view of the AG-UI comparison, the fourth the protocol map, the fifth the first view of OpenUI
    alts.forEach((alt) => expect(alt.length).toBeGreaterThan(40));
    expect(alts[0]).toContain('ask-agent');
    expect(alts[1]).toContain('LangSmith');
    expect(alts[2]).toContain('AG-UI');
    expect(alts[3]).toContain('A2A');
    expect(alts[4]).toContain('OpenUI');
  });

  it('has an interactive comparison with AG-UI after the step-by-step picture', () => {
    const out = html();
    expect(out).toContain('>Our old way vs AG-UI</h2>');
    expect(out.indexOf('/diagrams/turn.svg')).toBeLessThan(out.indexOf('/diagrams/agui-ours.svg'));
  });

  it('gives each picture a heading', () => {
    const out = html();
    expect(out).toContain('>Architecture</h2>');
    expect(out).toContain('>One turn, step by step</h2>');
  });

  it('has a protocol map after the comparison, showing where AG-UI sits', () => {
    const out = html();
    expect(out).toContain('>Where the protocols sit</h2>');
    expect(out.indexOf('/diagrams/agui-ours.svg')).toBeLessThan(out.indexOf('/diagrams/protocols.svg'));
  });

  it('has an OpenUI against A2UI section after the protocol map', () => {
    const out = html();
    expect(out).toContain('>OpenUI vs A2UI</h2>');
    expect(out.indexOf('/diagrams/protocols.svg')).toBeLessThan(out.indexOf('/diagrams/openui-replaces.svg'));
  });

  it('says how to redraw them', () => {
    expect(html()).toContain('./commands.sh to-ask-ui');
  });
});
