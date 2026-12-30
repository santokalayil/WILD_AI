// What the view layer and a transport agree on. No React and no A2UI imports on purpose: the view layer (web today,
// maybe React Native later) plugs in through the handlers below. The one transport is agui.ts, which speaks AG-UI.

export interface SessionHandlers {
  onText(text: string): void;
  /** A sub-agent run has started. Everything it says or does after this carries its `run` id; the main agent's carries none.
   *  The name is the agent's, so two runs of one agent have the same name and different ids. `task` is what the run was
   *  asked, when the agent said (it tells two runs of one agent apart). */
  onSubagent(run: string, name: string, task?: string): void;
  /** A piece of a message that is still being written; pieces with the same id belong to one message. `run` is the
   *  sub-agent run that wrote it, none for the main agent. */
  onTextDelta(id: string, text: string, run?: string): void;
  /** What the agent is doing now, such as "Looking up the customer…". `kind` says what sort of step it is ("tool",
   *  "subagent", "model" or "update") so it can have its own icon; `run` is the sub-agent run it belongs to, if any. */
  onStatus(text: string, info?: {kind?: string; run?: string}): void;
  /** A piece of the model's reasoning summary; pieces with the same id belong to one block. Not part of the transcript.
   *  `run` is the sub-agent run that thought it, none for the main agent. */
  onReasoningDelta(id: string, text: string, run?: string): void;
  /** A tool was called: its name, its arguments as text (JSON, possibly cut) and the sub-agent run that made the call,
   *  none for the main agent. Not part of the transcript. */
  onToolCall(id: string, name: string, args: string, run?: string): void;
  /** What the tool of the call with this id gave back, as text (possibly cut). */
  onToolResult(id: string, content: string): void;
  onA2ui(message: unknown): Promise<void> | void;
  onError(message: string): void;
  onBusy(busy: boolean): void;
  /** The user typed instead of answering: these forms (by surface id) are given up on, so the view should lock them. */
  onSkipped(surfaceIds: string[]): void;
}

/**
 * What the page needs from a transport: send what the user typed, send what the user clicked. The AG-UI
 * transport (agui.ts) implements it, so the view layer holds a `Session` and not a class.
 */
export interface Session {
  sendText(text: string): Promise<void>;
  sendAction(action: unknown): Promise<void>;
}
