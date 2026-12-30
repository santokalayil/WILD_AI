// Settings for the page. Change a default here, or override one for a single visit with a URL parameter,
// with no rebuild: http://localhost:8000/?stagger=off

export interface PageConfig {
  /** Fade widgets in, and when several arrive together show them one after another (see `nextReveal`). */
  staggerWidgets: boolean;
}

export const DEFAULTS: PageConfig = {staggerWidgets: true};

const ON = new Set(['on', '1', 'true']);
const OFF = new Set(['off', '0', 'false']);

/** The settings for this visit: the defaults, changed by any parameter in the URL's query string. */
export function readConfig(search: string, defaults: PageConfig = DEFAULTS): PageConfig {
  const params = new URLSearchParams(search);
  const asked = params.get('stagger')?.toLowerCase() ?? '';
  return {
    staggerWidgets: ON.has(asked) ? true : OFF.has(asked) ? false : defaults.staggerWidgets,
  };
}
