import {A2uiSurface} from '@a2ui/react';
import {useEffect, useRef, useState, type FormEvent} from 'react';
import {capabilitiesOf, createProcessor, type Processor} from './a2ui';
import {ReasoningPane} from './ReasoningPane';
import {AgentBubble} from './AgentBubble';
import {StatusSteps} from './StatusSteps';
import {SurfaceFrame} from './SurfaceFrame';
import {readConfig} from './config';
import {AguiSession} from './agui';
import type {Session, SessionHandlers} from './session';
import {addReasoning, NO_REASONING, type Reasoning} from './reasoning';
import {NO_RUNS, addRun, labelOf, taskOf, type Runs} from './speakers';
import {NO_STEPS, startStep, type Steps} from './steps';
import {appendDelta, nextReveal, type Item} from './transcript';
import {WorkBlock} from './WorkBlock';
import {finishWork, hasCall, newWork, setCallResult, settle, updateLastWork, updateWork, workCall, workReasoning, workStatus} from './work';

function sessionId(): string {
  const key = 'ask-ui-session';
  let id = sessionStorage.getItem(key);
  if (!id) {
    id = crypto.randomUUID();
    sessionStorage.setItem(key, id);
  }
  return id;
}

export default function App() {
  const [{progress, showReasoning, showToolCalls}] = useState(() => readConfig(window.location.search)); // ?progress=, ?reasoning=, ?calls= for one visit
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [kinds, setKinds] = useState<Record<string, string>>({}); // what kind of step each line of the bottom box is, for its icon
  const [steps, setSteps] = useState<Steps>(NO_STEPS); // what the agent is doing now, and what it has finished
  const [reasoning, setReasoning] = useState<Reasoning>(NO_REASONING); // the model's reasoning summary, until the next question
  const [draft, setDraft] = useState('');
  const [answered, setAnswered] = useState<ReadonlySet<string>>(new Set());
  const [runs, setRuns] = useState<Runs>(NO_RUNS); // the sub-agent runs of the chat, so each can be named and numbered
  const [, redraw] = useState(0);
  const bottom = useRef<HTMLDivElement>(null);

  // Built once. The session and the processor point at each other, so they are made together.
  const [{session, processor}] = useState(() => {
    let turn = 0; // which question the agent is on; runs are numbered within one
    const inline = progress === 'inline';
    const bottom = progress === 'bottom';
    const handlers: SessionHandlers = {
      onText: (text) => setItems((list) => [...list, {kind: 'agent', text}]),
      onSubagent: (run, name, task) => setRuns((known) => addRun(known, run, name, turn, task)),
      onTextDelta: (id, text, run) => {
        if (bottom) setSteps(NO_STEPS); // the answer is arriving, so the box at the bottom is no longer needed
        setItems((list) => appendDelta(inline ? updateLastWork(list, settle) : list, id, text, run)); // the block in the chat stops pulsing
      },
      onStatus: (line, info) => {
        if (inline) setItems((list) => updateWork(list, (work) => workStatus(work, line, info?.kind)));
        else if (bottom) {
          setSteps((current) => startStep(current, line));
          if (info?.kind) setKinds((known) => ({...known, [line.trim()]: info.kind as string}));
        }
      },
      onReasoningDelta: (id, text, run) => {
        if (!showReasoning) return;
        if (inline) setItems((list) => updateWork(list, (work) => workReasoning(work, id, text, run)));
        else if (bottom) setReasoning((current) => addReasoning(current, id, text));
      },
      onToolCall: (id, name, args, run) => {
        if (!inline || !showToolCalls) return; // the list lives in the turn's block, so only the inline view has it
        // A paused run that resumes reports its question's call again; the block that has it keeps the one row.
        setItems((list) => (hasCall(list, id) ? list : updateWork(list, (work) => workCall(work, {id, name, args, run}))));
      },
      onToolResult: (id, content) => {
        if (inline && showToolCalls) setItems((list) => setCallResult(list, id, content));
      },
      onSkipped: (ids) => setAnswered((done) => new Set([...done, ...ids])), // typed text gave up on these forms
      onError: (text) => setItems((list) => [...list, {kind: 'error', text}]),
      onBusy: (isBusy) => {
        setBusy(isBusy);
        if (isBusy) turn += 1;
        if (inline) {
          // A run starts: its block goes into the chat now, just above whatever the run answers, and stays there.
          setItems((list) => (isBusy ? [...list, {kind: 'work', work: newWork()}] : updateLastWork(list, finishWork)));
        }
        if (bottom) {
          if (isBusy) setReasoning(NO_REASONING); // a new question: the last summary is about the one before
          setSteps(isBusy ? startStep(NO_STEPS, 'Thinking…') : NO_STEPS); // at once, before the agent's own lines arrive
          if (isBusy) setKinds({'Thinking…': 'model'});
        }
      },
      onA2ui: async (message) => {
        if (bottom) setSteps(NO_STEPS);
        if (inline) setItems((list) => updateLastWork(list, settle)); // a widget is the answer: the block stops pulsing
        await made.processMessagesAsync(message as Parameters<Processor['processMessagesAsync']>[0]);
      },
    };
    // The page talks AG-UI to the relay, which passes the stream on to the agent server.
    const capabilities = () => capabilitiesOf(made);
    const created: Session = new AguiSession(sessionId(), handlers, '/api/ag-ui', undefined, capabilities);
    const made: Processor = createProcessor((action) => {
      // Lock the form the moment it is answered, before the server replies, so it cannot be sent twice.
      setAnswered((ids) => new Set(ids).add(action.surfaceId));
      void created.sendAction(action);
    });
    return {session: created, processor: made};
  });

  useEffect(() => {
    const current = processor;
    const known = new Set<string>();
    const {staggerWidgets} = readConfig(window.location.search);
    let revealFreeAt = 0; // when the last widget's reveal is finished, so widgets that arrive together are spaced out
    const sync = () => {
      const fresh = [...current.model.surfacesMap.keys()].filter((id) => !known.has(id));
      fresh.forEach((id) => known.add(id));
      const now = performance.now();
      const added = fresh.map((id) => {
        if (!staggerWidgets) return {kind: 'surface' as const, id}; // no delay at all: shown at once, no fade
        const reveal = nextReveal(revealFreeAt, now);
        revealFreeAt = reveal.freeAt;
        return {kind: 'surface' as const, id, delay: reveal.delay};
      });
      if (added.length) setItems((list) => [...list, ...added]);
      redraw((n) => n + 1);
    };
    const created = current.onSurfaceCreated(sync);
    const deleted = current.onSurfaceDeleted(sync);
    return () => {
      created.unsubscribe();
      deleted.unsubscribe();
    };
  }, [processor]);

  useEffect(() => {
    bottom.current?.scrollIntoView({block: 'end'});
  }, [items]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const text = draft.trim();
    if (!text || busy) return;
    setDraft('');
    setItems((list) => [...list, {kind: 'user', text}]);
    void session.sendText(text);
  };

  return (
    <main className="chat">
      <h1>ask-ui</h1>
      <div className="transcript" aria-live="polite">
        {items.map((item, index) => {
          if (item.kind === 'surface') {
            const surface = processor.model.surfacesMap.get(item.id);
            return surface ? (
              <SurfaceFrame answered={answered.has(item.id)} delay={item.delay} key={`s-${item.id}`}>
                <A2uiSurface surface={surface} />
              </SurfaceFrame>
            ) : null;
          }
          if (item.kind === 'work') return <WorkBlock work={item.work} runs={runs} key={`w-${index}`} />;
          if (item.kind === 'agent') {
            return <AgentBubble text={item.text} speaker={labelOf(runs, item.run)} task={taskOf(runs, item.run)} key={index} />;
          }
          return (
            <p className={`bubble ${item.kind}`} key={index}>
              {item.text}
            </p>
          );
        })}
        <div ref={bottom} />
      </div>
      {progress === 'bottom' && (
        <>
          <ReasoningPane reasoning={reasoning} busy={busy} />
          <StatusSteps steps={steps} kinds={kinds} />
        </>
      )}
      <form className="composer" onSubmit={submit}>
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Ask something, for example: give me the customer details"
          aria-label="Message"
        />
        <button type="submit" disabled={busy || !draft.trim()}>
          {busy ? '…' : 'Send'}
        </button>
      </form>
    </main>
  );
}
