import {describe, expect, it} from 'vitest';
import {
  A2UI_ACTIVITY,
  ANSWER_EVENT,
  AguiSession,
  CANCEL_EVENT,
  CAPABILITIES_CONTEXT,
} from './agui';
import type {SessionHandlers} from './session';

// --- a fake server: each call to fetch plays back the next scripted run as AG-UI server-sent events ---------

type Wire = Record<string, unknown>;

function sse(events: Wire[]): Response {
  const body = events.map((event) => `data: ${JSON.stringify(event)}\n\n`).join('');
  return new Response(body, {headers: {'content-type': 'text/event-stream'}});
}

function scripted(...runs: Wire[][]) {
  const calls: {url: string; body: Record<string, any>}[] = [];
  const queue = [...runs];
  const fetchFn = async (url: string, init: RequestInit) => {
    calls.push({url, body: JSON.parse(String(init.body))});
    const next = queue.shift();
    if (!next) throw new TypeError('the scripted server has no more runs');
    return sse(next);
  };
  return {fetchFn, calls};
}

const started = {type: 'RUN_STARTED', threadId: 's1', runId: 'r1'};
const finished = (outcome?: Wire): Wire => ({type: 'RUN_FINISHED', threadId: 's1', runId: 'r1', ...(outcome ? {outcome} : {})});
const paused = (...interrupts: Wire[]): Wire => finished({type: 'interrupt', interrupts});
const question = (id: string, surfaceId: string): Wire => ({id, reason: 'input_required', metadata: {surfaceId}});
const message = (id: string, ...pieces: string[]): Wire[] => [
  {type: 'TEXT_MESSAGE_START', messageId: id, role: 'assistant'},
  ...pieces.map((delta) => ({type: 'TEXT_MESSAGE_CONTENT', messageId: id, delta})),
  {type: 'TEXT_MESSAGE_END', messageId: id},
];
const snapshot = (messageId: string, operations: Wire[]): Wire => ({
  type: 'ACTIVITY_SNAPSHOT',
  messageId,
  activityType: A2UI_ACTIVITY,
  content: {a2ui_operations: operations},
  replace: true,
});

function recorder() {
  const log: string[] = [];
  const handlers: SessionHandlers = {
    onText: (text) => log.push(`text:${text}`),
    onSubagent: (run, name, task) => log.push(`subagent:${run}:${name}${task ? `:${task}` : ''}`),
    onTextDelta: (id, text, run) => log.push(`delta:${id}:${text}${run ? `@${run}` : ''}`),
    onStatus: (text, info) => log.push(`status:${text}${info?.kind ? `#${info.kind}` : ''}${info?.run ? `@${info.run}` : ''}`),
    onReasoningDelta: (id, text, run) => log.push(`reasoning:${id}:${text}${run ? `@${run}` : ''}`),
    onToolCall: (id, name, args, run) => log.push(`call:${id}:${name}:${args}${run ? `@${run}` : ''}`),
    onToolResult: (id, content) => log.push(`result:${id}:${content}`),
    onA2ui: (message) => {
      log.push(`a2ui:${JSON.stringify(message)}`);
    },
    onError: (text) => log.push(`error:${text}`),
    onBusy: (busy) => log.push(`busy:${busy}`),
    onSkipped: (surfaceIds) => log.push(`skipped:${surfaceIds.join(',')}`),
  };
  return {log, handlers};
}

function sessionFor(server: ReturnType<typeof scripted>, capabilities?: () => unknown) {
  const {log, handlers} = recorder();
  return {session: new AguiSession('s1', handlers, '/api/ag-ui', server.fetchFn, capabilities), log};
}

const subagent = (runId: string, name: string, metadata?: unknown): Wire => ({type: 'SUBAGENT_STARTED', subagentRunId: runId, name, ...(metadata === undefined ? {} : {metadata})});
const wordsOf = (runId: string | undefined, messageId: string, delta: string): Wire[] => {
  const who = runId ? {subagentRunId: runId} : {};
  return [
    {type: 'TEXT_MESSAGE_START', messageId, role: 'assistant', ...who},
    {type: 'TEXT_MESSAGE_CONTENT', messageId, delta, ...who},
    {type: 'TEXT_MESSAGE_END', messageId, ...who},
  ];
};

describe('who says what', () => {
  it('tells the page when a run starts, with its name, and hands over the run with what it says', async () => {
    const server = scripted([started, ...wordsOf(undefined, 'm1', 'Main.'), subagent('r1', 'sales-analyst'), ...wordsOf('r1', 'x', 'Analyst.'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('subagent:r1:sales-analyst');
    expect(log).toContain('delta:m1:Main.');
    expect(log).toContain('delta:x:Analyst.@r1');
  });

  it('two runs of the same sub-agent are told apart by their run', async () => {
    const server = scripted([started, subagent('r1', 'sales-analyst'), subagent('r2', 'sales-analyst'), ...wordsOf('r1', 'x', 'One.'), ...wordsOf('r2', 'y', 'Two.'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('subagent:r1:sales-analyst');
    expect(log).toContain('subagent:r2:sales-analyst');
    expect(log).toContain('delta:x:One.@r1');
    expect(log).toContain('delta:y:Two.@r2');
  });

  it('hands over what a run was asked, when the start event says', async () => {
    const server = scripted([started, subagent('r1', 'sales-analyst', {task: 'Sajan'}), subagent('r2', 'sales-analyst', {task: 'kunjumon'}), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('subagent:r1:sales-analyst:Sajan');
    expect(log).toContain('subagent:r2:sales-analyst:kunjumon');
  });

  it('ignores a task that is not text, and metadata with no task', async () => {
    // (The AG-UI client itself refuses metadata that is not an object, so that never reaches the page.)
    const server = scripted([started, subagent('r1', 'a', {task: 42}), subagent('r2', 'b', {}), subagent('r3', 'c'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('subagent:r1:a');
    expect(log).toContain('subagent:r2:b');
    expect(log).toContain('subagent:r3:c');
  });

  it('hands over the run with the reasoning of a sub-agent', async () => {
    const block = (runId: string | undefined, id: string, delta: string): Wire[] => {
      const who = runId ? {subagentRunId: runId} : {};
      return [
        {type: 'REASONING_START', messageId: id, ...who},
        {type: 'REASONING_MESSAGE_START', messageId: id, role: 'reasoning', ...who},
        {type: 'REASONING_MESSAGE_CONTENT', messageId: id, delta, ...who},
        {type: 'REASONING_MESSAGE_END', messageId: id, ...who},
        {type: 'REASONING_END', messageId: id, ...who},
      ];
    };
    const server = scripted([started, subagent('r1', 'sales-analyst'), ...block('r1', 'rx', 'Compare.'), ...block(undefined, 'rm', 'Plan.'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('reasoning:rx:Compare.@r1');
    expect(log).toContain('reasoning:rm:Plan.');
  });

  it('hands over what kind a step is and the run it belongs to', async () => {
    const step = (name: string, extra: Wire): Wire[] => [
      {type: 'STEP_STARTED', stepName: name, ...extra},
      {type: 'STEP_FINISHED', stepName: name, ...extra},
    ];
    const server = scripted([started, subagent('r1', 'sales-analyst'), ...step('Reading the sales figures…', {metadata: {kind: 'tool'}, subagentRunId: 'r1'}), ...step('Thinking…', {metadata: {kind: 'model'}}), ...step('Plain', {}), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('status:Reading the sales figures…#tool@r1');
    expect(log).toContain('status:Thinking…#model');
    expect(log).toContain('status:Plain');
  });

  it('hands over a run it was never told about as it is, and does not fail', async () => {
    const server = scripted([started, ...wordsOf('ghost', 'x', 'Hi.'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('delta:x:Hi.@ghost');
  });
});

describe('what the page sends', () => {
  it('posts a run input to the endpoint, with the session as the thread and the text as the newest user message', async () => {
    const server = scripted([started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('hello');
    expect(server.calls).toHaveLength(1);
    const {url, body} = server.calls[0];
    expect(url).toBe('/api/ag-ui');
    expect(body.threadId).toBe('s1');
    expect(body.runId).toBeTruthy();
    expect(body.messages.at(-1)).toMatchObject({role: 'user', content: 'hello'});
  });

  it('puts what the page can draw in one context entry, asked for again on every run', async () => {
    const server = scripted([started, finished()], [started, finished()]);
    let level = 'one';
    const {session} = sessionFor(server, () => ({'1.0': {supportedCatalogIds: [level]}}));
    await session.sendText('a');
    level = 'two';
    await session.sendText('b');
    const entries = server.calls.map((call) => call.body.context.filter((c: any) => c.description === CAPABILITIES_CONTEXT));
    expect(entries.map((e: any[]) => JSON.parse(e[0].value))).toEqual([
      {'1.0': {supportedCatalogIds: ['one']}},
      {'1.0': {supportedCatalogIds: ['two']}},
    ]);
  });

  it('sends no capabilities entry when it has none to give', async () => {
    const server = scripted([started, finished()]);
    await sessionFor(server).session.sendText('a');
    expect(server.calls[0].body.context).toEqual([]);
  });

  it('every run has its own run id', async () => {
    const server = scripted([started, finished()], [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('a');
    await session.sendText('b');
    expect(server.calls[0].body.runId).not.toBe(server.calls[1].body.runId);
  });
});

describe('what the page shows', () => {
  it('shows a message as the pieces arrive, under the id of the message, and marks the page busy for the run', async () => {
    const server = scripted([started, ...message('m1', 'Hel', 'lo'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('hi');
    expect(log).toEqual(['busy:true', 'delta:m1:Hel', 'delta:m1:lo', 'busy:false']);
  });

  it('shows each step as the line of what the agent is doing', async () => {
    const server = scripted([
      started,
      {type: 'STEP_STARTED', stepName: 'Looking up the customer…'},
      {type: 'STEP_FINISHED', stepName: 'Looking up the customer…'},
      finished(),
    ]);
    const {session, log} = sessionFor(server);
    await session.sendText('hi');
    expect(log).toContain('status:Looking up the customer…');
  });

  it('hands every operation of an A2UI snapshot to the renderer, in order', async () => {
    const one = {version: '1.0', createSurface: {surfaceId: 'f1'}};
    const two = {version: '1.0', updateComponents: {surfaceId: 'f1', components: []}};
    const server = scripted([started, snapshot('a2ui-surface-r1-f1', [one, two]), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('hi');
    expect(log.filter((line) => line.startsWith('a2ui:'))).toEqual([`a2ui:${JSON.stringify(one)}`, `a2ui:${JSON.stringify(two)}`]);
  });

  it('applies only the new operations when a snapshot grows, because each snapshot replays the whole surface', async () => {
    const one = {version: '1.0', createSurface: {surfaceId: 'f1'}};
    const two = {version: '1.0', updateComponents: {surfaceId: 'f1', components: []}};
    const id = 'a2ui-surface-r1-f1';
    const server = scripted([started, snapshot(id, [one]), snapshot(id, [one, two]), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('hi');
    expect(log.filter((line) => line.startsWith('a2ui:'))).toEqual([`a2ui:${JSON.stringify(one)}`, `a2ui:${JSON.stringify(two)}`]);
  });

  it('draws two different surfaces even if they share operations in shape', async () => {
    const a = {version: '1.0', createSurface: {surfaceId: 'f1'}};
    const b = {version: '1.0', createSurface: {surfaceId: 'f2'}};
    const server = scripted([started, snapshot('a2ui-surface-r1-f1', [a]), snapshot('a2ui-surface-r1-f2', [b]), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('hi');
    expect(log.filter((line) => line.startsWith('a2ui:'))).toHaveLength(2);
  });

  it('ignores an activity that is not an A2UI surface', async () => {
    const server = scripted([started, {...snapshot('x', [{a: 1}]), activityType: 'something-else'}, finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('hi');
    expect(log.some((line) => line.startsWith('a2ui:'))).toBe(false);
  });

  it('says a form could not be drawn when the renderer throws, and carries on with the run', async () => {
    const op = {version: '1.0', createSurface: {surfaceId: 'f1'}};
    const server = scripted([started, snapshot('a2ui-surface-r1-f1', [op]), ...message('m1', 'after'), finished()]);
    const {log, handlers} = recorder();
    const session = new AguiSession('s1', {...handlers, onA2ui: () => {throw new Error('bad');}}, '/api/ag-ui', server.fetchFn);
    await session.sendText('hi');
    expect(log).toContain('error:A form could not be drawn.');
    expect(log).toContain('delta:m1:after');
  });
});

describe('when something goes wrong', () => {
  it('shows the sentence of a run error and stops being busy', async () => {
    const server = scripted([started, {type: 'RUN_ERROR', message: 'The agent failed this turn.'}]);
    const {session, log} = sessionFor(server);
    await session.sendText('hi');
    expect(log).toContain('error:The agent failed this turn.');
    expect(log.filter((line) => line.startsWith('error:'))).toHaveLength(1); // not shown twice
    expect(log.at(-1)).toBe('busy:false');
  });

  it('says it could not reach the server when the request fails', async () => {
    const {log, handlers} = recorder();
    const session = new AguiSession('s1', handlers, '/api/ag-ui', async () => {
      throw new TypeError('fetch failed');
    });
    await session.sendText('hi');
    expect(log).toEqual(['busy:true', 'error:Could not reach the server.', 'busy:false']);
  });

  it('says the server answered with a status when it is not a success', async () => {
    const {log, handlers} = recorder();
    const session = new AguiSession('s1', handlers, '/api/ag-ui', async () => new Response('no', {status: 502}));
    await session.sendText('hi');
    expect(log.some((line) => line.startsWith('error:'))).toBe(true);
    expect(log.at(-1)).toBe('busy:false');
  });
});

describe('a question for the user', () => {
  const ask = (...questions: Wire[]) => [started, ...message('m0', 'Which one?'), paused(...questions)];

  it('is answered by a resume entry for that question with the answer as its payload', async () => {
    const server = scripted(ask(question('i1', 'f1')), [started, ...message('m1', 'Thanks'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f1', context: {customer_name: 'sajan'}});
    expect(server.calls[1].body.resume).toEqual([{interruptId: 'i1', status: 'resolved', payload: {customer_name: 'sajan'}}]);
    expect(log).toContain('delta:m1:Thanks');
  });

  it('is cancelled by a resume entry with the cancelled status and no payload when the user clicks Skip', async () => {
    const server = scripted(ask(question('i1', 'f1')), [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('details');
    await session.sendAction({name: CANCEL_EVENT, surfaceId: 'f1'});
    expect(server.calls[1].body.resume).toEqual([{interruptId: 'i1', status: 'cancelled'}]);
  });

  it('waits until every open question is answered, then sends one resume that covers them all', async () => {
    const server = scripted(ask(question('i1', 'f1'), question('i2', 'f2')), [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('two');
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f2', context: {customer_name: 'b'}});
    expect(server.calls).toHaveLength(1); // one question still open: nothing is sent yet
    await session.sendAction({name: CANCEL_EVENT, surfaceId: 'f1'});
    expect(server.calls).toHaveLength(2);
    const resume = server.calls[1].body.resume;
    expect(resume).toHaveLength(2);
    expect(resume).toContainEqual({interruptId: 'i2', status: 'resolved', payload: {customer_name: 'b'}});
    expect(resume).toContainEqual({interruptId: 'i1', status: 'cancelled'});
  });

  it('matches an answer to its question by the surface of the form that was clicked', async () => {
    const server = scripted(ask(question('i1', 'f1'), question('i2', 'f2')), [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('two');
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f1', context: {customer_name: 'a'}});
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f2', context: {customer_name: 'b'}});
    expect(server.calls[1].body.resume).toContainEqual({interruptId: 'i1', status: 'resolved', payload: {customer_name: 'a'}});
    expect(server.calls[1].body.resume).toContainEqual({interruptId: 'i2', status: 'resolved', payload: {customer_name: 'b'}});
  });

  it('is answered even when the form named no surface, if only one question is open', async () => {
    const server = scripted(ask({id: 'i1', reason: 'input_required'}), [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('details');
    await session.sendAction({name: ANSWER_EVENT, context: {customer_name: 'sajan'}});
    expect(server.calls[1].body.resume).toEqual([{interruptId: 'i1', status: 'resolved', payload: {customer_name: 'sajan'}}]);
  });

  it('the same form answered twice counts once', async () => {
    const server = scripted(ask(question('i1', 'f1'), question('i2', 'f2')), [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('two');
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f1', context: {customer_name: 'a'}});
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f1', context: {customer_name: 'changed'}});
    expect(server.calls).toHaveLength(1);
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f2', context: {customer_name: 'b'}});
    expect(server.calls[1].body.resume).toContainEqual({interruptId: 'i1', status: 'resolved', payload: {customer_name: 'a'}});
  });

  it('typed text while a question is open skips it with a cancelled resume, then runs the text', async () => {
    const server = scripted(ask(question('i1', 'f1')), [started, ...message('m1', 'Okay.'), finished()], [started, finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(server.calls).toHaveLength(3);
    expect(server.calls[1].body.resume).toEqual([{interruptId: 'i1', status: 'cancelled'}]); // the AG-UI client demands a resume
    expect(server.calls[2].body.resume).toBeUndefined(); // the text is a run of its own
    expect(server.calls[2].body.messages.at(-1)).toMatchObject({role: 'user', content: 'something else'});
    expect(log).toContain('skipped:f1');
    expect(log).not.toContain('text:Please answer the form above first.');
  });

  it("the agent's reply to the skip that typing causes is not shown; the answer to the typed text is", async () => {
    const server = scripted(
      ask(question('i1', 'f1')),
      [started, ...message('m1', 'The selection was ', 'canceled.'), finished()],
      [started, ...message('m2', 'Here ', 'you go.'), finished()],
    );
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(log.filter((line) => line.startsWith('delta:'))).toEqual(['delta:m0:Which one?', 'delta:m2:Here ', 'delta:m2:you go.']); // m1 is the skip's reply
  });

  it('the steps and reasoning of that skip are not shown either', async () => {
    const step = (name: string): Wire[] => [
      {type: 'STEP_STARTED', stepName: name},
      {type: 'STEP_FINISHED', stepName: name},
    ];
    const server = scripted(ask(question('i1', 'f1')), [started, ...step('Skip step'), finished()], [started, ...step('Real step'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(log.filter((line) => line.startsWith('status:'))).toEqual(['status:Real step']);
  });

  it('if the skip makes the agent ask something new, what it said with the new question is shown', async () => {
    const server = scripted(ask(question('i1', 'f1')), [started, ...message('m1', 'Which one instead?'), paused(question('i2', 'f2'))]);
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(log).toContain('delta:m1:Which one instead?');
  });

  it('words held back during a skip are let go when the skip fails, so nothing is lost', async () => {
    const server = scripted(ask(question('i1', 'f1')), [started, ...message('m1', 'Half a reply'), {type: 'RUN_ERROR', message: 'boom'}]);
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(log).toContain('error:boom');
    expect(log).toContain('delta:m1:Half a reply');
  });

  it('typed text while several questions are open cancels every one of them, a half answer included', async () => {
    const server = scripted(ask(question('i1', 'f1'), question('i2', 'f2')), [started, finished()], [started, finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('two');
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f1', context: {customer_name: 'a'}}); // half answered, not sent
    await session.sendText('never mind');
    expect(server.calls).toHaveLength(3);
    expect(server.calls[1].body.resume).toEqual([
      {interruptId: 'i1', status: 'cancelled'},
      {interruptId: 'i2', status: 'cancelled'},
    ]);
    expect(log).toContain('skipped:f1,f2');
  });

  it('typed text while nothing is open reports nothing skipped', async () => {
    const server = scripted([started, finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('hello');
    expect(server.calls).toHaveLength(1);
    expect(log.filter((line) => line.startsWith('skipped:'))).toEqual([]);
  });

  it('a question with no surface id is still cancelled, there is just no form to lock', async () => {
    const server = scripted([started, paused({id: 'i1', reason: 'input_required'})], [started, finished()], [started, finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(server.calls).toHaveLength(3);
    expect(server.calls[1].body.resume).toEqual([{interruptId: 'i1', status: 'cancelled'}]);
    expect(log).toContain('skipped:'); // called with an empty list
  });

  it('after the skip a later typed message is an ordinary run', async () => {
    const server = scripted(ask(question('i1', 'f1')), [started, finished()], [started, finished()], [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    await session.sendText('and another');
    expect(server.calls).toHaveLength(4);
    expect(server.calls[3].body.resume).toBeUndefined();
  });

  it('if the skip makes the agent ask something new, the typed text is not run on top of it', async () => {
    const server = scripted(ask(question('i1', 'f1')), ask(question('i2', 'f2')), [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(server.calls).toHaveLength(2); // the skip ran, the text did not
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f2', context: {customer_name: 'b'}}); // the new question is open
    expect(server.calls[2].body.resume).toEqual([{interruptId: 'i2', status: 'resolved', payload: {customer_name: 'b'}}]);
  });

  it('if the skip cannot reach the server, the text is not sent either', async () => {
    const server = scripted(ask(question('i1', 'f1'))); // no run is left for the skip
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(server.calls).toHaveLength(2); // the skip was tried, the text was not
    expect(log).toContain('error:Could not reach the server.');
  });

  it('a click that is not an answer or a skip is not sent while a question is open', async () => {
    const server = scripted(ask(question('i1', 'f1')));
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendAction({name: 'something_else', surfaceId: 'f1'});
    expect(server.calls).toHaveLength(1);
    expect(log).toContain('text:Please answer the form above first.');
  });

  it('after the question is answered the next typed message is an ordinary run', async () => {
    const server = scripted(ask(question('i1', 'f1')), [started, finished()], [started, finished()]);
    const {session} = sessionFor(server);
    await session.sendText('details');
    await session.sendAction({name: ANSWER_EVENT, surfaceId: 'f1', context: {customer_name: 'a'}});
    await session.sendText('thanks');
    expect(server.calls).toHaveLength(3);
    expect(server.calls[2].body.resume).toBeUndefined();
    expect(server.calls[2].body.messages.at(-1)).toMatchObject({role: 'user', content: 'thanks'});
  });

  it('a click with nothing open is sent as a user message holding the action, as the old page did', async () => {
    const server = scripted([started, finished()]);
    const {session} = sessionFor(server);
    await session.sendAction({name: 'provide_customer_name', surfaceId: 'f9', context: {customer_name: 'x'}});
    const sent = server.calls[0].body.messages.at(-1);
    expect(sent.role).toBe('user');
    expect(JSON.parse(sent.content)).toEqual({
      version: '1.0',
      action: {name: 'provide_customer_name', surfaceId: 'f9', context: {customer_name: 'x'}},
    });
  });
});

describe("the model's reasoning summary", () => {
  const thinking = (id: string, ...pieces: string[]): Wire[] => [
    {type: 'REASONING_START', messageId: id},
    {type: 'REASONING_MESSAGE_START', messageId: id, role: 'reasoning'},
    ...pieces.map((delta) => ({type: 'REASONING_MESSAGE_CONTENT', messageId: id, delta})),
    {type: 'REASONING_MESSAGE_END', messageId: id},
    {type: 'REASONING_END', messageId: id},
  ];

  it('reaches the page piece by piece, apart from the answer', async () => {
    const server = scripted([started, ...thinking('t1', 'Compare ', 'the months.'), ...message('m1', 'Done.'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toEqual(['busy:true', 'reasoning:t1:Compare ', 'reasoning:t1:the months.', 'delta:m1:Done.', 'busy:false']);
  });

  it('is not shown as a status line and not as chat text', async () => {
    const server = scripted([started, ...thinking('t1', 'Secret-ish notes.'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log.some((line) => line.startsWith('status:') || line.startsWith('text:') || line.startsWith('delta:'))).toBe(false);
  });
});

// --- tool calls: the page is told what each call used and what it gave back --------------------------------------

const toolCall = (id: string, name: string, args: string[], runId?: string): Wire[] => {
  const who = runId ? {subagentRunId: runId} : {};
  return [
    {type: 'TOOL_CALL_START', toolCallId: id, toolCallName: name, ...who},
    ...args.map((delta) => ({type: 'TOOL_CALL_ARGS', toolCallId: id, delta, ...who})),
    {type: 'TOOL_CALL_END', toolCallId: id, ...who},
  ];
};
const toolResult = (id: string, content: string, runId?: string): Wire => ({
  type: 'TOOL_CALL_RESULT',
  messageId: `res-${id}`,
  toolCallId: id,
  content,
  role: 'tool',
  ...(runId ? {subagentRunId: runId} : {}),
});

describe('tool calls', () => {
  it('hands over a call whole, with its arguments put together from the pieces', async () => {
    const server = scripted([started, ...toolCall('c1', 'get_sales', ['{"customer', '_name": "Sajan"}']), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log.filter((line) => line.startsWith('call:'))).toEqual(['call:c1:get_sales:{"customer_name": "Sajan"}']);
  });

  it('hands over what the tool gave back, with the id of its call', async () => {
    const server = scripted([started, ...toolCall('c1', 'get_sales', ['{}']), toolResult('c1', 'Sajan: 120, 90'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('result:c1:Sajan: 120, 90');
  });

  it('shows a result that arrives as a list of text parts as one text', async () => {
    const parts = [{type: 'text', text: 'Sajan: '}, {type: 'text', text: '120'}];
    const server = scripted([started, ...toolCall('c1', 'get_sales', ['{}']), {...toolResult('c1', ''), content: parts}, finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('result:c1:Sajan: 120');
  });

  it('says which run made a call, once the run was announced', async () => {
    const server = scripted([started, subagent('r1', 'sales-analyst'), ...toolCall('c1', 'get_sales', ['{}'], 'r1'), toolResult('c1', 'ok', 'r1'), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('call:c1:get_sales:{}@r1');
  });

  it('a call of the main agent has no run', async () => {
    const server = scripted([started, ...toolCall('c1', 'get_sales', ['{}']), finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('call:c1:get_sales:{}');
  });

  it('keeps parallel calls apart by their ids, even when their pieces arrive mixed', async () => {
    const server = scripted([
      started,
      {type: 'TOOL_CALL_START', toolCallId: 'a', toolCallName: 'get_sales'},
      {type: 'TOOL_CALL_START', toolCallId: 'b', toolCallName: 'get_sales'},
      {type: 'TOOL_CALL_ARGS', toolCallId: 'a', delta: '{"n":1}'},
      {type: 'TOOL_CALL_ARGS', toolCallId: 'b', delta: '{"n":2}'},
      {type: 'TOOL_CALL_END', toolCallId: 'a'},
      {type: 'TOOL_CALL_END', toolCallId: 'b'},
      finished(),
    ]);
    const {session, log} = sessionFor(server);
    await session.sendText('go');
    expect(log).toContain('call:a:get_sales:{"n":1}');
    expect(log).toContain('call:b:get_sales:{"n":2}');
  });

  it('does not show the calls of the skip that typing causes', async () => {
    const server = scripted([started, ...message('m0', 'Which one?'), paused(question('i1', 'f1'))], [started, ...toolCall('c9', 'noise', ['{}']), toolResult('c9', 'x'), finished()], [started, finished()]);
    const {session, log} = sessionFor(server);
    await session.sendText('details');
    await session.sendText('something else');
    expect(log.filter((line) => line.startsWith('call:') || line.startsWith('result:'))).toEqual([]);
  });
});
