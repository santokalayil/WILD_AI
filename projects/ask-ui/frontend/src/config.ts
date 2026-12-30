// Settings for the page. Change a default here, or override one for a single visit with a URL parameter,
// with no rebuild: http://localhost:8000/?stagger=off or ?transport=ag-ui

export interface PageConfig {
  /** Fade widgets in, and when several arrive together show them one after another (see `nextReveal`). */
  staggerWidgets: boolean;
  /**
   * How the page talks to the agent: our own stream ('sse', POST /api/agent) or AG-UI ('ag-ui', POST /api/ag-ui,
   * which needs an agent server behind the relay). Our own stream stays the default until the page has moved.
   */
  transport: 'sse' | 'ag-ui';
}

export const DEFAULTS: PageConfig = {staggerWidgets: true, transport: 'sse'};

const ON = new Set(['on', '1', 'true']);
const OFF = new Set(['off', '0', 'false']);

/** The settings for this visit: the defaults, changed by any parameter in the URL's query string. */
export function readConfig(search: string, defaults: PageConfig = DEFAULTS): PageConfig {
  const params = new URLSearchParams(search);
  const asked = params.get('stagger')?.toLowerCase() ?? '';
  const transport = params.get('transport')?.toLowerCase() ?? '';
  return {
    staggerWidgets: ON.has(asked) ? true : OFF.has(asked) ? false : defaults.staggerWidgets,
    transport: transport === 'ag-ui' || transport === 'sse' ? transport : defaults.transport,
  };
}
