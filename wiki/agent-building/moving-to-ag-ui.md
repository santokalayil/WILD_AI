# Moving Our Agent to AG-UI: Versions and Step Log

> Sources: npm and PyPI package pages; AG-UI interrupts docs and resume spec (docs.ag-ui.com); LangGraph interrupt docs; @ag-ui/a2ui-middleware README and code; ag-ui-protocol 1.0.1 Python package; this repo's [ask-agent](../../projects/ask-agent/README.md) project; our own runs, 2026-12-30
> Raw: [Moving our agent to AG-UI: versions checked and step 1 result](../../raw/agent-building/2026-12-30-ag-ui-move-versions-and-step-1.md)
> Updated: 2026-12-30

## Overview
We moved the link between the agent and the page from our own six-event stream to AG-UI, one step at a time, with the old stream kept until the page had switched. The move is finished: the old stream was retired in step 5. The A2UI screens will ride inside an AG-UI `ACTIVITY_SNAPSHOT`, as described in [Where AG-UI, A2UI, A2A and MCP Sit](agent-protocol-map.md). This article records the versions we checked, what the libraries can and cannot do, and what each step found. Each step is one code commit and one commit for what it taught.

## Versions
A2UI needed no upgrade: the A2UI SDK is 0.15.0 with core 0.10.0 on PyPI, and the page packages are `web_core` 0.19.1 and `react` 0.17.3 on npm, which is what our projects already use. For AG-UI the released packages are `ag-ui-protocol` 1.0.1 for Python and `@ag-ui/client`, `@ag-ui/core` and `@ag-ui/encoder` 1.0.9 for JavaScript.

## What the released Python package covers
`ag-ui-protocol` 1.0.1 already has everything the plan needs, checked by importing it: activity snapshot and delta events, interrupts (`outcome` on a finished run, a `resume` field on the run input, and the `Interrupt`, `ResumeEntry` and `RunFinishedInterruptOutcome` types), sub-agent events and reasoning events. A snapshot built with a 1.0 A2UI operation encodes without trouble. The run input takes camelCase keys. The library accepts an empty text delta, so our code skips empty text itself.

## The A2UI middleware: young, JavaScript, and v0.9 by default
`@ag-ui/a2ui-middleware` is at 0.0.16, so it is young, and it is JavaScript. Our agent is Python, so we do not use it; we send the snapshots ourselves. Two facts from its README matter for the version question:
- It speaks A2UI 1.0 only when the host declares it: the catalog the host registers decides the protocol, and without a declaration it keeps emitting `version: "v0.9"`.
- The two versions are not interchangeable. A 1.0 catalog expects `{"@path": ...}` bindings and `{"@call": ...}` functions, and a v0.9 catalog expects `{"path": ...}` bindings. A payload that contradicts the declaration is never painted.

So the snapshot convention is the wrapper, and our own 1.0 operations go inside it. We write them in 1.0 ourselves.

## Steps
| Step | What | Status |
| --- | --- | --- |
| 1 | `POST /ag-ui` on ask-agent: a text turn as run started, text messages in pieces, run finished or run error | Done |
| 2 | A2UI screens as `ACTIVITY_SNAPSHOT` with version 1.0, and status lines as steps | Done |
| 3a | Pass `renderer_capabilities` on the AG-UI route, as one `context` entry | Done |
| 3b | `ask_user` forms as an AG-UI interrupt and the answer as `resume` | Done |
| 3c | Check the resume ids, answer several questions at once, and accept a cancelled resume | Done |
| 3d | A Skip button on every question, so a user can send the cancel | Done |
| 4 | The page reads the stream with `@ag-ui/client` and passes the operations to the A2UI processor it already has | Done |
| 5 | Our own stream is retired and the page, relay and agent speak AG-UI only; the demo agent moves into ask-agent; wiki and explainer updated | Done |

## Step 1: what was built and found
`ask_agent/ag_ui.py` turns our turn events into AG-UI events, and `POST /ag-ui` serves them. The thread id is the session id and the text is the newest user message. Pieces of one message that share an id become one AG-UI message, and a failed turn closes any open message and ends with a run error carrying a fixed sentence, never the exception text. Screens and status lines are dropped for now, and `POST /turn` is unchanged. Run against the real model, the reply arrived as a started run, one assistant message written in pieces, and a finished run; a body that is not an AG-UI run input got a 422. The ask-agent tests passed, 284 of them, 9 new.

## Step 2: what was built and found
An A2UI screen now leaves as an `ACTIVITY_SNAPSHOT` with `activityType` `a2ui-surface`, `replace` true and the operations under `content.a2ui_operations`. A status line becomes a step: it starts when the line arrives and finishes when the next line arrives or the run ends. The ask-agent tests passed, 291 of them. Run against the real model with a chart request, the stream was a started run, eight status lines as steps, one snapshot and a finished run.
- **One operation paints a whole screen.** In A2UI 1.0 the `createSurface` message carries its components inline, so the chart snapshot held a single operation. The snapshot still holds a list, because a surface can get more operations later, and each snapshot is a full replay of the surface.
- **The message id includes the run id.** The convention in the AG-UI middleware keys the id on the outer tool call. Ours is `a2ui-surface-<runId>-<surfaceId>`, so a surface id that the model reuses in a later run does not overwrite the earlier screen. This is our choice.
- **Status lines are steps, not tool calls.** AG-UI has a step event pair with a free-text name, which fits a line like Drawing a chart. The alternatives were a custom event or real tool-call events; a step needs no extra convention. This is our choice, and how a page shows steps is decided in step 4.
- **Not carried yet:** `renderer_capabilities`. On the AG-UI route the agent treats a run as if the page sent nothing, which allows every catalog. Step 3a carries it.

## Step 3a: what was built and found
AG-UI has no field for what the page can draw, so the page lists it in the run input's `context` list: one entry whose `description` is `A2UI renderer capabilities` and whose `value` is the A2UI capabilities as JSON text, for example `{"1.0": {"supportedCatalogIds": [...]}}`. The route reads that entry, checks it with the A2UI capabilities model and hands it to the agent, which adapts the same way as on `POST /turn`. The ask-agent tests passed, 295 of them, 4 new.
- **The entry is our own convention.** The AG-UI middleware uses a `context` entry for its schema, so a `context` entry is the nearest fit, but the description string and the JSON shape are our choice, not the standard's.
- **A bad entry is a 422, a missing one is not an error.** Text that is not JSON, JSON that is not an object, or an object that is not capabilities gets a 422 with the reason. Other `context` entries are ignored, and no entry means the page sent nothing, which allows every catalog, the same as on `POST /turn`.
- **It works end to end.** Run against the real model, a chart request with a `context` entry that listed only the basic catalog drew no chart. The agent answered with a text bar chart and logged `catalogs=basic`, so the chart tool was hidden from it.

## Step 3b: what was built and found
A question for the user is the form as an `ACTIVITY_SNAPSHOT`, then a `RUN_FINISHED` whose `outcome` is `interrupt`, with the pause's id, the reason `input_required` and the JSON Schema of the answer. The answer is the next run's `resume` entry, with status `resolved` and the answer as `payload`. The route turns it into the same click message the page sends on `POST /turn`, so the agent has one way in and checks the answer the same way. The ask-agent tests passed, 309 of them, including a full pause-then-resume round trip through the real graph. Run against the real model, a request with no customer named ended run 1 with an interrupt whose schema asked for `customer_name`, and run 2 with the answer `Sajan` finished with the customer's details.
- **The port got an interrupt event.** `SanAgent` now yields an `InterruptEvent` (the pause id and the schema) after the form. LangGraph keeps the answer model as a class, so the schema is made from it at that point. `POST /turn` leaves the event out, because its stream has no event for it and the click is the answer there.
- **The interrupt reason is `input_required`.** AG-UI leaves the reason free text; this is A2A's word for a task that waits for the user. It is our choice.
- **A resume wins over the history.** A client sends the whole message history again, so the newest user message in it is the question that started the paused run, not the answer. When a resume is present it is used, and a bad resume is a 422 even if the history has a user message.
- **Three things were left out here, and step 3c added them.** A `cancelled` resume, more than one resume entry, and a check that `interruptId` is the pending one.
- **`ANSWER_EVENT` moved into the port.** The adapter needs the name to build the click message, and the port is the shared ground, so `ask_form` now imports it from there.

## Step 3c: ids, several questions and a cancelled resume
The AG-UI spec made these three things less optional than step 3b treated them. It says one `resume` list must address every open interrupt (and "Partial resumes are not supported"), that omission is not abandonment, and that a producer must not act on the strength of an absent entry. So a wrong id must not resume whatever is pending, and if the model asks two questions at once, the page has to answer both in one resume. The ask-agent tests passed, 327 of them.
- **Answers are passed by interrupt id.** The agent port takes `answers`, a map from interrupt id to answer. LangGraph resumes several pending interrupts the same way, with `Command(resume={id: value})`. The agent checks that the ids are exactly the open ones. If not, the run ends with a run error (code `invalid_resume`, a sentence written for the client), nothing runs, and the questions stay open. This is the spec's own option of rejecting the input; the spec's other option for an unknown entry, carrying on without it, would have left the real question uncovered.
- **Two questions at once now work.** A test with two parallel `ask_user` calls gets two snapshots and two interrupts, and one resume answers both. Answering only one is refused. Before this, the second question left the thread stuck.
- **A cancelled entry tells the model and the run carries on.** The spec sends a cancel with no payload and leaves its meaning to the agent. Ours returns a result that says the user chose not to answer.
- **Writing a tool result into the state was tried first and dropped.** It cleared a single pending question, but with two open questions, cancelling one left nothing pending and the other tool call without a result, so the other question was lost. A decline that goes through the resume map has no such case.
- **LangGraph checks the resume against the answer or a decline.** The resume schema is a root model of the answer model or a model with the one field `cancelled: true`, so a cancel, an answer and a mix go through one path, and anything else is refused the way a blank answer is. The schema shown to the client is still the plain answer, put in the interrupt value as `answer_schema`, because a decline is a status in AG-UI and not part of the answer. This is our choice.
- **The same entry twice is one answer.** The spec asks for safe replay. Two different answers for one id, or one id both answered and cancelled, get a 422.
- **Real model.** A request with no customer named paused with an interrupt; the cancelled resume finished the run. The model then asked in plain words which customer was meant, though the result said not to ask again. That is prompt tuning, not the protocol, and it is not fixed.

## Step 3d: a Skip button on every question
The protocol could take a cancel, but no form offered one. The form builder now adds a Skip button that sends a `user_cancel` event with nothing in it, so it works with the fields empty. It is on by default and `allow_cancel` in `widgets.toml` turns it off. The ask-agent tests passed, 335 of them.
- **One builder, both routes.** On `POST /turn` the click makes the agent resume every open question as cancelled, and the model is told that the user chose not to answer. On AG-UI the page turns the same click into a `cancelled` resume entry (step 4).
- **The click names no question, so it skips every open one.** Usually there is one. With two open at once, Skip on either form skips both on `POST /turn`; the AG-UI route can do better, because a resume names each interrupt.
- **Checked in a real browser.** Against the real model, a request with no customer named drew a form with the two customers as buttons, an "other" box and a Skip button. Clicking Skip with nothing typed locked and faded the form like an answered one, and the model replied that the selection was cancelled and asked for a name. The existing answered-form lock needed no change.

## Step 4: the page reads AG-UI
The page now has a second transport, `AguiSession` in `frontend/src/agui.ts`, built on `@ag-ui/client` 1.0.9. It is chosen with `?transport=ag-ui` and the default stays on our own stream until step 5. The relay needed no change, because the pass-through route from the last step already carries the stream. The page tests passed, 158 of them, 24 of them new, and breaking each of three rules made a test fail.
- **It works without CopilotKit.** The client reads our activity snapshots and interrupts through a plain subscriber, so the open question from the earlier steps is answered: `@ag-ui/client` alone is enough for a page that is not CopilotKit.
- **A snapshot repeats the whole surface.** The page remembers the operations it already applied for each message id and passes on only the new ones, so the processor never sees a surface created twice.
- **A click names its question by surface id.** The agent puts the surface id in the interrupt, and the page matches the click to the open question by it. With one open question it needs no match.
- **One resume, all questions.** The page sends a resume only when every open question has an answer or a skip, as the protocol requires; a skip goes out as a `cancelled` entry.
- **Checked in a real browser.** With `?transport=ag-ui` and the real model, a text turn streamed into one bubble, a bar chart drew, a question showed its buttons and the answer locked and faded the form, and Skip ended the turn and left the thread free for the next message. Every request went to `/api/ag-ui` and none to `/api/agent`.
- **History round-trip.** The client sends the whole message history, activity messages included, on each run, and the Python run input accepted it with no change.

## Step 5: the own stream is retired
The page, the relay and the agent now speak AG-UI only. The `POST /turn` route and its server-sent events are gone from ask-agent, `POST /api/agent` and its runner, remote client and demo agent are gone from ask-ui, and the page lost its own-stream client and the `?transport=` setting. The ask-agent tests passed, 344 of them, the ask-ui server tests 10, and the page tests 150.
- **The demo agent became an adapter.** It lived in ask-ui and spoke only our own stream. In ask-agent it is a second adapter of the `Agent` port (`ask_agent/demo.py`), selected with `ASK_AGENT_DEMO=1`, so the same AG-UI route serves it and the page can still be tried with no model and no env file. This is the first time the port paid off by itself.
- **ask-ui became a plain relay.** It has one route, `POST /api/ag-ui`, and serves the built page. It needs an agent server, so `AGENT_URL` now defaults to where ask-agent normally runs, and a stopped agent gives a 502 with a fixed sentence. The unused A2UI dependency went too.
- **Checked in a real browser, with no URL parameter.** Against the scripted demo agent the form drew, the answer came back, the form locked, and every request went to `/api/ag-ui`; the old route answered 404 on the new server. Against the real model a bar chart drew, a question was answered and locked, a question was skipped, and a normal message worked afterwards. One earlier run of my browser script failed with a detached frame error before any result, and a rerun passed; I did not find the cause.
- **The explainer was out of date.** It said our own stream was what ran. The architecture arrows now name `/api/ag-ui` and `/ag-ui`, the protocol map marks AG-UI as used (the page reads it with `@ag-ui/client`, no CopilotKit), and the old stream is a labelled view of what AG-UI replaced. The AG-UI view now says what we really do: we did not take the ready-made `ag-ui-langgraph` package, we kept our own translator and added AG-UI output to it.
- **Left on purpose.** `SanAgent` still understands a form click that arrives as a message (answer, Skip, or a blank answer), and 19 uses in its tests still drive that path. Only a client other than our page would send it now. Removing it means rewriting those tests to use the `answers` argument.

## After step 5: typed text while a question is open
Typing while a form was open used to get "Please answer the form above first." and nothing was sent, so a user who never clicks a button was stuck. Typed text now means the user walked away from the question.
- **The rule lives in the port.** `Agent.run_turn` skips every open question (an answer of `cancelled()` for each) and then runs the text as the next turn, so every adapter gets it. If the skip makes the agent ask something new, the text is not run on top of it. A click on a form is not a walk away.
- **No keyword list.** Any typed text counts, so "never mind" or another language works the same as "cancel".
- **The page cannot send a plain run.** The AG-UI client (1.0.9) throws "Thread has 1 pending interrupt(s) not addressed by resume: i1" before it sends anything. So the page sends the skip as a cancelled resume of its own, locks those forms, and then sends the text. The port rule is for a client that sends the text with no resume.
- **A half answer is dropped.** With two forms open and one answered, typing cancels both.
- **Cost.** One extra short model call, for the reply to the skip.
- **Checked.** ask-agent 352 tests and the page 156 passed. In a real browser, with the real agent graph and a scripted model, the form locked, the transcript read in order (typed text, reply to the skip, answer), and three requests went out: the text, the cancelled resume, the text again.
- **A trap for scripted servers.** A scripted-model server built without the tests' `conftest.py` failed on its first model call, because importing `ask_agent` loads the repo env file, which turns tracing on. Turn tracing off before the import. The cause of the empty reply list was not checked, and a few scripted runs made before the fix may have been traced.

## What is not checked
- Two questions open at once on the AG-UI page: tested with a scripted stream only, not with the real model in a browser.
- Typed text while a question is open, with the real model: only a scripted model was used, so what the model says after the skip is not checked.
- Whether the real model behaves with two parallel questions: that case is tested with the scripted model only.
- The prompt: after a cancel or a Skip, the model follows the cancel but can still ask for the name in plain words. Both real runs did, though the tool result says not to ask again.
  - **Option, not done:** one short rule in the system prompt, for example that a skipped question is not asked again and the agent offers what it can do without the answer. It changes the system prompt, so it affects prompt caching a little, and it needs real-model re-runs to show it works.
- The middleware's code was only searched for version strings and its README read; none of it was run.

## See Also
- [Where AG-UI, A2UI, A2A and MCP Sit](agent-protocol-map.md)
- [AG-UI Compared With Our Own Stream](ag-ui-versus-our-stream.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
