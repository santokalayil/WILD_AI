import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {AgentBubble} from './AgentBubble';

describe('AgentBubble', () => {
  it('is the main agent\'s message with no name above it', () => {
    const out = renderToStaticMarkup(<AgentBubble text="Hello." />);
    expect(out).toContain('Hello.');
    expect(out).not.toContain('class="who"');
    expect(out).not.toContain('sub');
  });

  it('says who is speaking when a sub-agent wrote it, with the agent icon', () => {
    const out = renderToStaticMarkup(<AgentBubble text="Sajan peaked in June." speaker="sales-analyst" />);
    expect(out).toContain('class="who"');
    expect(out).toContain('sales-analyst');
    expect(out).toContain('data-icon="agent"');
    expect(out).toContain('Sajan peaked in June.');
    expect(out).toMatch(/class="bubble agent markdown sub"/);
  });

  it('shows the name as plain text', () => {
    expect(renderToStaticMarkup(<AgentBubble text="x" speaker="<b>bad</b>" />)).not.toContain('<b>');
  });

  it('shows what the sub-agent was asked next to its name', () => {
    const out = renderToStaticMarkup(<AgentBubble text="Peaked in June." speaker="sales-analyst #1" task="Sajan" />);
    expect(out).toContain('sales-analyst #1');
    expect(out).toMatch(/class="task"[^>]*>[^<]*Sajan/);
  });

  it('writes the question as plain text', () => {
    const out = renderToStaticMarkup(<AgentBubble text="x" speaker="a" task="<img src=x onerror=alert(1)>" />);
    expect(out).not.toContain('<img');
  });

  it('shows no question line for the main agent or when none was given', () => {
    expect(renderToStaticMarkup(<AgentBubble text="x" speaker="a" />)).not.toContain('class="task"');
    expect(renderToStaticMarkup(<AgentBubble text="x" />)).not.toContain('class="task"');
  });
});
