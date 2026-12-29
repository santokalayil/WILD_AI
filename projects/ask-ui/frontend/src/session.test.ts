import {describe, expect, it} from 'vitest';
import {AgentSession, parseSse, type SessionHandlers} from './session';

function bodyOf(chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
}

async function collect(body: ReadableStream<Uint8Array>) {
  const out = [];
  for await (const event of parseSse(body)) out.push(event);
  return out;
}

describe('parseSse', () => {
  it('parses events even when a chunk ends in the middle of one', async () => {
    const events = await collect(
      bodyOf(['event: text\ndata: {"text":"he', 'llo"}\n\nevent: done\ndata: {}\n\n']),
    );
    expect(events).toEqual([
      {event: 'text', data: {text: 'hello'}},
      {event: 'done', data: {}},
    ]);
  });

  it('handles CRLF line endings and skips comments', async () => {
    const events = await collect(bodyOf([': keep-alive\r\n\r\nevent: text\r\ndata: {"text":"a"}\r\n\r\n']));
    expect(events).toEqual([{event: 'text', data: {text: 'a'}}]);
  });
});

function recorder() {
  const log: string[] = [];
  const handlers: SessionHandlers = {
    onText: (text) => log.push(`text:${text}`),
    onTextDelta: (id, text) => log.push(`delta:${id}:${text}`),
    onStatus: (text) => log.push(`status:${text}`),
    onA2ui: (message) => {
      log.push(`a2ui:${JSON.stringify(message)}`);
    },
    onError: (message) => log.push(`error:${message}`),
    onBusy: (busy) => log.push(`busy:${busy}`),
  };
  return {log, handlers};
}

function fakeFetch(response: () => Response) {
  const calls: {url: string; body: unknown}[] = [];
  const fetchFn = (async (url: string, init: RequestInit) => {
    calls.push({url, body: JSON.parse(init.body as string)});
    return response();
  }) as unknown as typeof fetch;
  return {calls, fetchFn};
}

describe('AgentSession', () => {
  it('posts text with the session id and routes the streamed events', async () => {
    const {log, handlers} = recorder();
    const {calls, fetchFn} = fakeFetch(
      () =>
        new Response(
          bodyOf([
            'event: text\ndata: {"text":"hi"}\n\n',
            'event: a2ui\ndata: {"createSurface":{}}\n\n',
            'event: done\ndata: {}\n\n',
          ]),
        ),
    );
    await new AgentSession('s1', handlers, '/api/agent', fetchFn).sendText('hello');
    expect(calls).toEqual([{url: '/api/agent', body: {session_id: 's1', text: 'hello'}}]);
    expect(log).toEqual(['busy:true', 'text:hi', 'a2ui:{"createSurface":{}}', 'busy:false']);
  });

  it('routes streamed pieces and status lines to their own handlers', async () => {
    const {log, handlers} = recorder();
    const {fetchFn} = fakeFetch(
      () =>
        new Response(
          bodyOf([
            'event: status\ndata: {"text":"Drawing a chart\u2026"}\n\n',
            'event: text_delta\ndata: {"id":"m1","text":"Hel"}\n\n',
            'event: text_delta\ndata: {"id":"m1","text":"lo"}\n\n',
            'event: done\ndata: {}\n\n',
          ]),
        ),
    );
    await new AgentSession('s1', handlers, '/api/agent', fetchFn).sendText('hi');
    expect(log).toEqual(['busy:true', 'status:Drawing a chart\u2026', 'delta:m1:Hel', 'delta:m1:lo', 'busy:false']);
  });

  it('posts an action as a renderer message', async () => {
    const {handlers} = recorder();
    const {calls, fetchFn} = fakeFetch(() => new Response(bodyOf(['event: done\ndata: {}\n\n'])));
    await new AgentSession('s1', handlers, '/api/agent', fetchFn).sendAction({name: 'go'});
    expect(calls[0].body).toEqual({
      session_id: 's1',
      renderer_message: {version: '1.0', action: {name: 'go'}},
    });
  });

  it('sends what the page can draw with every typed message and every click, asking again each time', async () => {
    const {handlers} = recorder();
    const {calls, fetchFn} = fakeFetch(() => new Response(bodyOf(['event: done\ndata: {}\n\n'])));
    let n = 0;
    const capabilities = () => ({'1.0': {supportedCatalogIds: [`catalog-${++n}`]}});
    const session = new AgentSession('s1', handlers, '/api/agent', fetchFn, capabilities);
    await session.sendText('hello');
    await session.sendAction({name: 'go'});
    expect(calls[0].body).toEqual({
      session_id: 's1',
      text: 'hello',
      renderer_capabilities: {'1.0': {supportedCatalogIds: ['catalog-1']}},
    });
    expect(calls[1].body).toMatchObject({renderer_capabilities: {'1.0': {supportedCatalogIds: ['catalog-2']}}});
  });

  it('leaves the field out when the page gives no capabilities', async () => {
    const {handlers} = recorder();
    const {calls, fetchFn} = fakeFetch(() => new Response(bodyOf(['event: done\ndata: {}\n\n'])));
    await new AgentSession('s1', handlers, '/api/agent', fetchFn).sendText('hello');
    expect(calls[0].body).toEqual({session_id: 's1', text: 'hello'});
  });

  it('reports a server error status and always clears busy', async () => {
    const {log, handlers} = recorder();
    const {fetchFn} = fakeFetch(() => new Response('nope', {status: 500}));
    await new AgentSession('s1', handlers, '/api/agent', fetchFn).sendText('x');
    expect(log).toEqual(['busy:true', 'error:The server answered 500.', 'busy:false']);
  });

  it('reports an unreachable server', async () => {
    const {log, handlers} = recorder();
    const fetchFn = (async () => {
      throw new TypeError('network');
    }) as unknown as typeof fetch;
    await new AgentSession('s1', handlers, '/api/agent', fetchFn).sendText('x');
    expect(log).toEqual(['busy:true', 'error:Could not reach the server.', 'busy:false']);
  });

  it('keeps going when one a2ui message cannot be drawn', async () => {
    const {log, handlers} = recorder();
    handlers.onA2ui = (message) => {
      if ((message as {bad?: boolean}).bad) throw new Error('cannot draw');
    };
    const {fetchFn} = fakeFetch(
      () =>
        new Response(
          bodyOf([
            'event: a2ui\ndata: {"bad":true}\n\n',
            'event: text\ndata: {"text":"after"}\n\n',
          ]),
        ),
    );
    await new AgentSession('s1', handlers, '/api/agent', fetchFn).sendText('x');
    expect(log).toEqual(['busy:true', 'error:A form could not be drawn.', 'text:after', 'busy:false']);
  });
});
