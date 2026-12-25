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
});
