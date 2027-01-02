import {renderToStaticMarkup} from 'react-dom/server';
import {describe, expect, it} from 'vitest';

import {Markdown} from './Markdown';

const html = (text: string) => renderToStaticMarkup(<Markdown text={text} />);

describe('Markdown', () => {
  it('shows bold, lists and code', () => {
    expect(html('I am **SanAI**')).toContain('<strong>SanAI</strong>');
    expect(html('- one\n- two')).toContain('<li>one</li>');
    expect(html('use `x`')).toContain('<code>x</code>');
  });

  it('keeps plain text as it is', () => {
    expect(html('Hi! How can I help?')).toBe('<p>Hi! How can I help?</p>');
  });

  it('never renders raw HTML from the model', () => {
    const out = html('<script>alert(1)</script> <img src=x onerror=alert(1)>');
    expect(out).not.toContain('<script');
    expect(out).not.toContain('<img');
    expect(out).not.toContain('onerror=alert(1)>');
  });

  it('drops images, so the model cannot make the page load a remote picture', () => {
    expect(html('![logo](https://example.com/p.png)')).not.toContain('<img');
  });

  it('refuses javascript: links', () => {
    expect(html('[click](javascript:alert(1))')).not.toContain('javascript:');
  });

  it('opens real links in a new tab without handing over the page', () => {
    const out = html('[docs](https://example.com)');
    expect(out).toContain('href="https://example.com"');
    expect(out).toContain('target="_blank"');
    expect(out).toContain('rel="noopener noreferrer"');
  });

  // Tables are a GFM extension, not plain markdown: without it a table shows as one paragraph of pipe characters.
  const TABLE = '| Month | Growth vs. January |\n|---|---:|\n| Jan | 0% |\n| Feb | +37.5% |';

  it('draws a markdown table as a table', () => {
    const out = html(TABLE);
    expect(out).toContain('<table>');
    expect(out).toContain('<th>Month</th>');
    expect(out).toMatch(/<td[^>]*>\+37\.5%<\/td>/);
    expect(out).not.toContain('|---');
  });

  it('keeps the column alignment the model asked for', () => {
    expect(html(TABLE)).toMatch(/<th[^>]*style="text-align:right"[^>]*>Growth vs\. January<\/th>/);
  });

  it('draws a table that sits between two paragraphs', () => {
    const out = html('Using January as the baseline:\n\n' + TABLE + '\n\nSo, by June, sales were 62.5% above January.');
    expect(out).toMatch(/<p>Using January as the baseline:<\/p>\s*<table>/);
    expect(out).toMatch(/<\/table>\s*<p>So, by June/);
  });

  it('shows strikethrough and task lists too', () => {
    expect(html('~~old~~')).toContain('<del>old</del>');
    expect(html('- [x] done')).toContain('type="checkbox"');
  });

  it('still never renders raw HTML, images or javascript: links inside a table', () => {
    const out = html('| a | b |\n|---|---|\n| <script>alert(1)</script> | ![x](https://example.com/p.png) |\n| [go](javascript:alert(1)) | <img src=x onerror=alert(1)> |');
    expect(out).toContain('<table>');
    expect(out).not.toContain('<script');
    expect(out).not.toContain('<img');
    expect(out).not.toContain('javascript:');
  });

  it('opens a link inside a table in a new tab without handing over the page', () => {
    const out = html('| a |\n|---|\n| [docs](https://example.com) |');
    expect(out).toContain('target="_blank"');
    expect(out).toContain('rel="noopener noreferrer"');
  });
});
