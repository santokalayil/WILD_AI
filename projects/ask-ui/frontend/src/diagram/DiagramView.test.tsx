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
    expect(alts).toHaveLength(3); // the third is the first view of the AG-UI comparison
    alts.forEach((alt) => expect(alt.length).toBeGreaterThan(40));
    expect(alts[0]).toContain('ask-agent');
    expect(alts[1]).toContain('LangSmith');
    expect(alts[2]).toContain('AG-UI');
  });

  it('has an interactive comparison with AG-UI after the step-by-step picture', () => {
    const out = html();
    expect(out).toContain('>Our way vs AG-UI</h2>');
    expect(out.indexOf('/diagrams/turn.svg')).toBeLessThan(out.indexOf('/diagrams/agui-ours.svg'));
  });

  it('gives each picture a heading', () => {
    const out = html();
    expect(out).toContain('>Architecture</h2>');
    expect(out).toContain('>One turn, step by step</h2>');
  });

  it('says how to redraw them', () => {
    expect(html()).toContain('./commands.sh to-ask-ui');
  });
});
