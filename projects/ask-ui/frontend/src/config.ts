// Settings for the page. Change a default here, or override one for a single visit with a URL parameter,
// with no rebuild: http://localhost:8000/?stagger=off, ?reasoning=off, ?calls=off, ?progress=bottom or ?starters=A|B

export interface PageConfig {
  /** Fade widgets in, and when several arrive together show them one after another (see `nextReveal`). */
  staggerWidgets: boolean;
  /** Show the model's reasoning summary when the agent sends one. (A bundle that does not ask for it sends none.) */
  showReasoning: boolean;
  /**
   * Show each turn's tool calls (the tool, its arguments and what it gave back) as a list inside the turn's block. They
   * can hold customer data, so the agent has its own switches too (`tool_calls`, `tool_results` in widgets.toml); this
   * one only hides them on the page. It needs `progress: 'inline'`.
   */
  showToolCalls: boolean;
  /**
   * Where what the agent is doing (the steps, and the reasoning summary) is shown. `inline`: in a block inside each
   * turn, above its answer, kept after the turn. `bottom`: one box above the message box, reset on each question.
   * `off`: nowhere.
   */
  progress: Progress;
  /**
   * The buttons on an empty chat: a question each, sent as if typed. The defaults suit the demo agent, so a client's build
   * passes its own list as `defaults` to `readConfig`. An empty list shows none. `?starters=A|B` sets them for one visit and
   * `?starters=off` hides them.
   */
  starters: string[];
}

export type Progress = 'inline' | 'bottom' | 'off';
const PROGRESS: ReadonlySet<string> = new Set<Progress>(['inline', 'bottom', 'off']);

export const DEFAULTS: PageConfig = {
  staggerWidgets: true,
  showReasoning: true,
  showToolCalls: true,
  progress: 'inline',
  starters: ['Give me the customer details', 'Show the monthly sales as a chart', 'List the customers in a table'],
};

const ON = new Set(['on', '1', 'true']);
const OFF = new Set(['off', '0', 'false']);

/** The settings for this visit: the defaults, changed by any parameter in the URL's query string. */
export function readConfig(search: string, defaults: PageConfig = DEFAULTS): PageConfig {
  const params = new URLSearchParams(search);
  const choose = (name: string, fallback: boolean): boolean => {
    const asked = params.get(name)?.toLowerCase() ?? '';
    return ON.has(asked) ? true : OFF.has(asked) ? false : fallback;
  };
  const place = params.get('progress')?.toLowerCase() ?? '';
  return {
    staggerWidgets: choose('stagger', defaults.staggerWidgets),
    showReasoning: choose('reasoning', defaults.showReasoning),
    showToolCalls: choose('calls', defaults.showToolCalls),
    progress: PROGRESS.has(place) ? (place as Progress) : defaults.progress,
    starters: startersFrom(params.get('starters'), defaults.starters),
  };
}

/** `A|B` gives two starters (blanks dropped, the rest trimmed), `off` none; nothing usable keeps the defaults. */
function startersFrom(asked: string | null, fallback: string[]): string[] {
  if (asked === null) return fallback;
  if (OFF.has(asked.trim().toLowerCase())) return [];
  const list = asked.split('|').map((text) => text.trim()).filter(Boolean);
  return list.length > 0 ? list : fallback;
}
