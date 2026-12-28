# Asking the User with Forms

> Sources: LangChain and LangGraph documentation (interrupts, human-in-the-loop), collected 2026-12-25; LangGraph 1.3.6 source for `interrupt`; this repo's [ask_user.py](../../projects/ask-agent/ask_agent/ask_user.py), [ask_form.py](../../projects/ask-agent/ask_agent/ask_form.py), [forms.py](../../projects/ask-agent/ask_agent/forms.py), [san_agent.py](../../projects/ask-agent/ask_agent/san_agent.py) and [tests](../../projects/ask-agent/tests/test_ask_user.py)
> Raw: [Claude Platform Docs: Define tools](../../raw/agent-building/claude-define-tools.md); [LangGraph interrupts](../../raw/agent-building/langgraph-interrupts.md); [LangChain human-in-the-loop](../../raw/agent-building/langchain-human-in-the-loop.md); [LangGraph source: interrupt](../../raw/agent-building/langgraph-source-interrupt-function.md); [Slim catalog spike: our own run output](../../raw/agent-building/slim-catalog-spike-results.md)
> Updated: 2026-12-28

## Overview
When an agent needs a value it cannot get from a tool, it should ask the user, and the user's answer must come back in a shape the agent can trust. We first let the model write the form. A real model wired the button wrong, so a click sent an empty answer. The working pattern is an `ask_user` tool: the model only says which fields it needs, code builds the form, `interrupt` pauses the run, and the click resumes it.

## What failed first: model-written forms
- Live, the model drew a text box bound to a data path, but its button had an empty `context`, so clicking sent nothing. The turn log showed this (`Button event=... context={}`). The page and the user were fine.
- The model also tended to answer questions with the user's own details. Asked for customer details without a name, it used the signed-in user's name as the customer. The fix is a prompt rule against guessing or using placeholders, plus a form that makes the user type the value.
- Tool descriptions are the first lever. Claude's tool docs call detailed descriptions "by far the most important factor in tool performance" and say to explain what each parameter means and when the tool should or should not be used. State what a parameter is, not only its type, so that a customer name is not mistaken for the user's own name.
- Fix 2, a safety net that stayed: check every model-written form in code ([forms.py](../../projects/ask-agent/ask_agent/forms.py)). Each input must be passed by some button's event context, else the model gets one retry with the reason in the same thread. A live retry did produce a correct form.

## The pattern that works
1. The tool takes a title and 1 to 6 fields (a name, a label, an optional placeholder).
2. [`build_form`](../../projects/ask-agent/ask_agent/ask_form.py) returns one A2UI `createSurface` message. It gives a new surface id every time and wires the button to every field. It disables the button when a field is empty. The model's text is stored as plain data, so quotes cannot break the form.
3. The tool calls `interrupt` with that message, and the run pauses. The server sends the form to the page.
4. The click arrives as an action. The server resumes the same thread with `Command(resume=<click context>)`. The tool returns the answer to the model as JSON.

## How `interrupt` behaves
From the docs and source:
- It needs a checkpointer and a `thread_id`; the thread id tells the checkpointer which state to load.
- When resumed, the node starts again from its beginning, so code before the `interrupt` runs again. Keep it free of side effects.
- A typed `response_schema` is used to check the resume value. A Pydantic model, `TypedDict` or dataclass is validated. A plain dict is passed through unchecked. A bad value raises `ValidationError`, nothing is saved, and the same interrupt can be answered again.
- We build a Pydantic model per call from the form's fields: every field a non-empty string (spaces trimmed), no extra keys.

## Gotchas we hit
- **An empty `{}` resume is ignored.** LangGraph treats it as no answer and pauses again, which would draw the form twice. The server refuses an empty click in words and keeps the form open ([test](../../projects/ask-agent/tests/test_ask_user.py)).
- **Typed text while a form waits** must not start a new run, or the paused one breaks. The server replies that the form above must be answered first.
- **Only the form's own button** (event `user_answer`) counts as the answer.
- **The server does not reload.** Editing a tool file did not reach the running server, which kept using the old fixture until it was restarted.
- **Case-sensitive lookups** made "Sajan" miss a stored `sajan`. The customer lookup now ignores case and spaces ([test](../../projects/ask-agent/tests/test_san_agent.py)).

## Fix 2 or fix 3?
| | Check and retry (fix 2) | Form built in code (fix 3) |
|---|---|---|
| Button wiring | Caught only after the model gets it wrong | Right by construction |
| Cost | A retry is a second model call | None |
| Failure | After two bad tries the user sees an error | No such case |
| Flexibility | Any form the model can imagine | Only the field types the builder supports (text boxes today) |
| Effort | Done | A new tool, plus pause and resume in the server |
We use fix 3 for questions and keep fix 2 for UI the model still writes freely.

## Alternative
LangChain's human-in-the-loop middleware gives a ready-made decision set for tool calls: approve, edit, reject, or respond, the last meant for ask-user style tools. It fits approving a tool call better than collecting a free-form value, which is why we used `interrupt` directly.

## Choice fields
A field can carry a list of options. Code then draws buttons, a dropdown or chips instead of a text box (the rules are in [Asking with Choices](asking-with-choices-and-capabilities.md)). With no "other" box, the answer is checked against the options before the model sees it, so an answer that is not on the list is rejected and the same form can be answered again; with an other box, a typed answer is accepted. The prompt tells the model to pass options only when it knows every valid value, for example from a lookup tool. The basic A2UI catalog has no dropdown, so such a form names the page's own catalog. See [Building Your Own A2UI Widgets](own-a2ui-widgets.md) and [Asking with Choices](asking-with-choices-and-capabilities.md).

## Making the model ask instead of guessing
With a table tool available, "Give me the customer details" (no customer named) often got the customers table instead of a question: 3 tables, 1 dropdown form and 1 other widget in 5 fresh sessions. Two plain rules in the form part of the system prompt changed that, and neither names a customer or a tool of ours:
- When a request needs one specific item and the user has not named it in this message, ask which one; do not pick one from earlier messages and do not show every item instead of asking. That gave 4 dropdown forms and 1 table in 5.
- If a tool can list the valid values, call it first and pass them as the options. The unnamed chart request then gave a dropdown 4 times out of 4; before this line, 3 of 4 asked with a plain text box.

A request that names the customer still drew its chart. The two lines are dropped for a page that cannot draw forms, because the form tool is hidden there. See [A2UI Custom Catalogs in Practice](a2ui-slim-catalogs-and-capabilities.md) for how the prompt adapts, and [the offline eval scenarios](ask-ui-offline-eval-scenarios.md), where scenarios 13 and 18 should be run several times and judged by rate.

## Not verified yet
Several `ask_user` calls in one turn (a second pause at the same time) are untested. The prompt asks for one call with every field.

## See Also
- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Locking an Answered A2UI Form](a2ui-locking-answered-forms.md)
- [Building Your Own A2UI Widgets](own-a2ui-widgets.md)
- [Asking with Choices](asking-with-choices-and-capabilities.md)
