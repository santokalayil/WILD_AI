// Talks to the agent server. No React and no A2UI imports on purpose: the view layer
// (web today, maybe React Native later) plugs in through the handlers below.

export interface SessionHandlers {
  onText(text: string): void;
  /** A piece of a message that is still being written; pieces with the same id belong to one message. */
  onTextDelta(id: string, text: string): void;
  /** What the agent is doing now, such as "Looking up the customer…". */
  onStatus(text: string): void;
  onA2ui(message: unknown): Promise<void> | void;
  onError(message: string): void;
  onBusy(busy: boolean): void;
}

/**
 * What the page needs from a transport: send what the user typed, send what the user clicked. Both transports
 * (our own stream here, AG-UI in agui.ts) implement it, so the view layer holds a `Session` and not a class.
 */
export interface Session {
  sendText(text: string): Promise<void>;
  sendAction(action: unknown): Promise<void>;
}

export interface SseEvent {
  event: string;
  data: unknown;
}

function parseBlock(block: string): SseEvent | null {
  let event = 'message';
  const data: string[] = [];
  for (const line of block.split('\n')) {
    if (line.startsWith(':')) continue; // comment, such as a keep-alive
    const colon = line.indexOf(':');
    const field = colon < 0 ? line : line.slice(0, colon);
    const value = colon < 0 ? '' : line.slice(colon + 1).replace(/^ /, '');
    if (field === 'event') event = value;
    else if (field === 'data') data.push(value);
  }
  return data.length ? {event, data: JSON.parse(data.join('\n'))} : null;
}

/** Read a server-sent-events body and yield each event once it is complete. */
export async function* parseSse(body: ReadableStream<Uint8Array>): AsyncGenerator<SseEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  for (;;) {
    const {done, value} = await reader.read();
    buffer = (buffer + decoder.decode(value, {stream: !done})).replace(/\r\n/g, '\n');
    let end: number;
    while ((end = buffer.indexOf('\n\n')) >= 0) {
      const parsed = parseBlock(buffer.slice(0, end));
      buffer = buffer.slice(end + 2);
      if (parsed) yield parsed;
    }
    if (done) return;
  }
}

export class AgentSession implements Session {
  readonly sessionId: string;
  private readonly handlers: SessionHandlers;
  private readonly endpoint: string;
  private readonly fetchFn: typeof fetch;
  private readonly capabilities?: () => unknown;

  /**
   * `capabilities` says what the page can draw (A2UI renderer capabilities). It is asked for again on
   * every message, because the spec scopes capabilities to the message that carries them.
   */
  constructor(
    sessionId: string,
    handlers: SessionHandlers,
    endpoint = '/api/agent',
    fetchFn: typeof fetch = (...args) => fetch(...args),
    capabilities?: () => unknown,
  ) {
    this.sessionId = sessionId;
    this.handlers = handlers;
    this.endpoint = endpoint;
    this.fetchFn = fetchFn;
    this.capabilities = capabilities;
  }

  /** The user typed a message. */
  sendText(text: string): Promise<void> {
    return this.post({text});
  }

  /** The user clicked something; `action` is the A2UI action payload from the renderer. */
  sendAction(action: unknown): Promise<void> {
    return this.post({renderer_message: {version: '1.0', action}});
  }

  private async post(body: object): Promise<void> {
    this.handlers.onBusy(true);
    try {
      const response = await this.fetchFn(this.endpoint, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          session_id: this.sessionId,
          ...body,
          ...(this.capabilities ? {renderer_capabilities: this.capabilities()} : {}),
        }),
      });
      if (!response.ok || !response.body) {
        this.handlers.onError(`The server answered ${response.status}.`);
        return;
      }
      for await (const {event, data} of parseSse(response.body)) {
        if (event === 'text') {
          this.handlers.onText((data as {text: string}).text);
        } else if (event === 'text_delta') {
          const piece = data as {id: string; text: string};
          this.handlers.onTextDelta(piece.id, piece.text);
        } else if (event === 'status') {
          this.handlers.onStatus((data as {text: string}).text);
        } else if (event === 'a2ui') {
          try {
            await this.handlers.onA2ui(data);
          } catch {
            this.handlers.onError('A form could not be drawn.');
          }
        } else if (event === 'error') {
          this.handlers.onError((data as {message: string}).message);
        }
      }
    } catch {
      this.handlers.onError('Could not reach the server.');
    } finally {
      this.handlers.onBusy(false);
    }
  }
}
