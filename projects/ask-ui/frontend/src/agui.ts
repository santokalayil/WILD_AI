// Talks to the agent server in AG-UI, with the official client (@ag-ui/client), and fills the handlers declared in
// session.ts, so the view layer does not depend on this transport. No React and no A2UI imports on purpose.
//
// What an AG-UI run looks like to the page:
//  - text arrives as messages written in pieces, a step is a line about what the agent is doing, and an A2UI
//    screen arrives as an activity snapshot holding the operations the renderer applies;
//  - a question for the user ends the run with an interrupt. The page shows the form (it came as a snapshot)
//    and the answer goes back as the next run's `resume`, one entry per open question. The spec wants one resume
//    to cover every open question, so with several forms the page waits until each is answered or skipped.

import {HttpAgent, type AgentSubscriber} from '@ag-ui/client';
import type {Session, SessionHandlers} from './session';

/** The activity type of an A2UI screen. Part of the convention used across the AG-UI ecosystem. */
export const A2UI_ACTIVITY = 'a2ui-surface';
/** The context entry that says what the page can draw. AG-UI has no field for it; this is our own convention. */
export const CAPABILITIES_CONTEXT = 'A2UI renderer capabilities';
/** The events a form's buttons send: the answer, and Skip (the user walks away from the question). */
export const ANSWER_EVENT = 'user_answer';
export const CANCEL_EVENT = 'user_cancel';

const ANSWER_FIRST = 'Please answer the form above first.';

interface OpenQuestion {
  id: string;
  surfaceId?: string;
}

interface ResumeEntry {
  interruptId: string;
  status: 'resolved' | 'cancelled';
  payload?: Record<string, unknown>;
}

interface Action {
  name?: string;
  surfaceId?: string;
  context?: Record<string, unknown>;
}

export class AguiSession implements Session {
  readonly sessionId: string;
  private readonly handlers: SessionHandlers;
  private readonly agent: HttpAgent;
  private readonly capabilities?: () => unknown;
  /** How many operations of each snapshot are already applied: a snapshot replays its whole surface. */
  private readonly applied = new Map<string, number>();
  /** The name of each sub-agent run the agent has announced. Everything a run says carries its run id, not its name. */
  private readonly runs = new Map<string, string>();
  /** The questions the last run left open, and the answers collected for them so far. */
  private open: OpenQuestion[] = [];
  private readonly collected = new Map<string, ResumeEntry>();
  private reported = false;
  /**
   * While the skip that typing causes is running, what the agent says in reply waits here. The reply to a skip ("the
   * selection was canceled") is not for the user: they typed something else and want the answer to that. It is let
   * go only if the skip leaves a question open or fails, so the user is never left without the reason.
   */
  private held: Array<[string, string]> | null = null;

  /**
   * `capabilities` says what the page can draw (A2UI renderer capabilities). It is asked for again on every
   * run, because the spec scopes capabilities to the message that carries them.
   */
  constructor(
    sessionId: string,
    handlers: SessionHandlers,
    endpoint = '/api/ag-ui',
    fetchFn: (url: string, init: RequestInit) => Promise<Response> = (url, init) => fetch(url, init),
    capabilities?: () => unknown,
  ) {
    this.sessionId = sessionId;
    this.handlers = handlers;
    this.capabilities = capabilities;
    // The thread is the session: the agent keeps one conversation per thread.
    this.agent = new HttpAgent({url: endpoint, threadId: sessionId, fetch: fetchFn});
  }

  /** The user typed a message. */
  async sendText(text: string): Promise<void> {
    if (this.open.length) {
      // Typing is walking away from the open questions, and a user who never clicks a button must not be stuck.
      // No keyword such as "cancel" is looked for: any typed text counts. The AG-UI client refuses a plain run while
      // questions are open ("not addressed by resume"), so the page does what Skip does for every open question, as
      // a run of its own, and sends the text after it. (The agent does the same for a client that sends text with
      // no resume.) A half answer is dropped with the rest.
      const open = this.open;
      this.handlers.onSkipped(open.flatMap((q) => (q.surfaceId === undefined ? [] : [q.surfaceId])));
      this.collected.clear();
      const held: Array<[string, string]> = [];
      this.held = held;
      try {
        await this.run({resume: open.map((q) => ({interruptId: q.id, status: 'cancelled' as const}))});
      } finally {
        this.held = null;
      }
      // The skip can fail, or make the agent ask something new. Either way the text must not run on top of a
      // question that is still open, so it is not sent, and what the agent said is shown after all.
      if (this.open.length) {
        for (const [id, delta] of held) this.handlers.onTextDelta(id, delta);
        return;
      }
    }
    this.agent.addMessage({id: crypto.randomUUID(), role: 'user', content: text});
    await this.run({});
  }

  /** The user clicked something; `action` is the A2UI action payload from the renderer. */
  async sendAction(action: unknown): Promise<void> {
    const {name, surfaceId, context} = (action ?? {}) as Action;
    if (!this.open.length) {
      // Nothing is waiting, so the click is an ordinary message holding the action, as it was before.
      const text = JSON.stringify({version: '1.0', action});
      this.agent.addMessage({id: crypto.randomUUID(), role: 'user', content: text});
      await this.run({});
      return;
    }
    const answers = name === ANSWER_EVENT || name === CANCEL_EVENT;
    // The form says which question it asks (the surface it was drawn on). A single open question needs no match.
    const target = this.open.find((q) => q.surfaceId !== undefined && q.surfaceId === surfaceId) ?? (this.open.length === 1 ? this.open[0] : undefined);
    if (!answers || !target) {
      this.handlers.onText(ANSWER_FIRST);
      return;
    }
    if (this.collected.has(target.id)) return; // that form was answered already
    this.collected.set(
      target.id,
      name === CANCEL_EVENT
        ? {interruptId: target.id, status: 'cancelled'}
        : {interruptId: target.id, status: 'resolved', payload: context ?? {}},
    );
    if (this.open.some((q) => !this.collected.has(q.id))) return; // one resume must cover every open question
    const resume = this.open.map((q) => this.collected.get(q.id) as ResumeEntry);
    this.collected.clear();
    await this.run({resume});
  }

  private async run(extra: {resume?: ResumeEntry[]}): Promise<void> {
    this.handlers.onBusy(true);
    this.reported = false;
    try {
      const capabilities = this.capabilities?.();
      await this.agent.runAgent(
        {
          runId: crypto.randomUUID(),
          context: capabilities === undefined ? [] : [{description: CAPABILITIES_CONTEXT, value: JSON.stringify(capabilities)}],
          ...extra,
        },
        this.subscriber(),
      );
    } catch {
      if (!this.reported) this.handlers.onError('Could not reach the server.'); // a run error was already shown
    } finally {
      this.handlers.onBusy(false);
    }
  }

  /** The name of the sub-agent a run id belongs to, or none for the main agent (no run) or a run never announced. */
  private speaker(run: string | undefined): string | undefined {
    return run === undefined ? undefined : this.runs.get(run);
  }

  private subscriber(): AgentSubscriber {
    return {
      onSubagentStartedEvent: ({event}) => {
        this.runs.set(event.subagentRunId, event.name);
      },
      onTextMessageContentEvent: ({event}) => {
        if (this.held) this.held.push([event.messageId, event.delta]);
        else this.handlers.onTextDelta(event.messageId, event.delta, this.speaker(event.subagentRunId));
      },
      onStepStartedEvent: ({event}) => {
        if (this.held) return; // a skip's steps are not worth a line
        const kind = (event.metadata as {kind?: unknown} | undefined)?.kind;
        this.handlers.onStatus(event.stepName, {kind: typeof kind === 'string' ? kind : undefined, speaker: this.speaker(event.subagentRunId)});
      },
      onReasoningMessageContentEvent: ({event}) => {
        if (!this.held) this.handlers.onReasoningDelta(event.messageId, event.delta, this.speaker(event.subagentRunId));
      },
      onActivitySnapshotEvent: async ({event}) => {
        if (event.activityType !== A2UI_ACTIVITY) return;
        const operations = (event.content as {a2ui_operations?: unknown[]}).a2ui_operations ?? [];
        const done = this.applied.get(event.messageId) ?? 0;
        this.applied.set(event.messageId, operations.length);
        for (const operation of operations.slice(done)) {
          try {
            await this.handlers.onA2ui(operation);
          } catch {
            this.handlers.onError('A form could not be drawn.');
          }
        }
      },
      onRunFinishedEvent: (params) => {
        // A question for the user leaves the run open until the answers come; anything else closes them all.
        this.open =
          params.outcome === 'interrupt'
            ? params.interrupts.map((i) => ({id: i.id, surfaceId: surfaceOf(i.metadata)}))
            : [];
        this.collected.clear();
      },
      onRunErrorEvent: ({event}) => {
        this.reported = true;
        this.handlers.onError(event.message);
      },
    };
  }
}

function surfaceOf(metadata: unknown): string | undefined {
  const surfaceId = (metadata as {surfaceId?: unknown} | null | undefined)?.surfaceId;
  return typeof surfaceId === 'string' ? surfaceId : undefined;
}
