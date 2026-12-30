// What the view layer and a transport agree on. No React and no A2UI imports on purpose: the view layer (web today,
// maybe React Native later) plugs in through the handlers below. The one transport is agui.ts, which speaks AG-UI.

export interface SessionHandlers {
  onText(text: string): void;
  /** A piece of a message that is still being written; pieces with the same id belong to one message. */
  onTextDelta(id: string, text: string, speaker?: string): void;
  /** What the agent is doing now, such as "Looking up the customer…". `kind` says what sort of step it is ("tool",
   *  "subagent", "model" or "update") so it can have its own icon; `speaker` is the sub-agent it belongs to, if any. */
  onStatus(text: string, info?: {kind?: string; speaker?: string}): void;
  /** A piece of the model's reasoning summary; pieces with the same id belong to one block. Not part of the transcript.
   *  `speaker` is the sub-agent that thought it, none for the main agent. */
  onReasoningDelta(id: string, text: string, speaker?: string): void;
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
