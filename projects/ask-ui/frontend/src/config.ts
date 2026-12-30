// Settings for the page. Change a default here, or override one for a single visit with a URL parameter,
// with no rebuild: http://localhost:8000/?stagger=off or ?reasoning=off

export interface PageConfig {
  /** Fade widgets in, and when several arrive together show them one after another (see `nextReveal`). */
  staggerWidgets: boolean;
  /** Show the model's reasoning summary when the agent sends one. (A bundle that does not ask for it sends none.) */
  showReasoning: boolean;
}

export const DEFAULTS: PageConfig = {staggerWidgets: true, showReasoning: true};

const ON = new Set(['on', '1', 'true']);
const OFF = new Set(['off', '0', 'false']);

/** The settings for this visit: the defaults, changed by any parameter in the URL's query string. */
export function readConfig(search: string, defaults: PageConfig = DEFAULTS): PageConfig {
  const params = new URLSearchParams(search);
  const choose = (name: string, fallback: boolean): boolean => {
    const asked = params.get(name)?.toLowerCase() ?? '';
    return ON.has(asked) ? true : OFF.has(asked) ? false : fallback;
  };
  return {
    staggerWidgets: choose('stagger', defaults.staggerWidgets),
    showReasoning: choose('reasoning', defaults.showReasoning),
  };
}
