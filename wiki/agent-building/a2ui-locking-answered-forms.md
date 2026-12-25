# Locking an Answered A2UI Form

> Sources: A2UI project, v1.0 protocol specification and issue 2932 (collected 2026-12-25); MDN Web Docs, the `inert` attribute; this repo's [SurfaceFrame](../../projects/ask-ui/frontend/src/SurfaceFrame.tsx)
> Raw: [Issue 2932](../../raw/agent-building/a2ui-issue-2932-post-action-surface-state.md); [Protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md); [MDN: inert](../../raw/agent-building/mdn-inert-attribute.md)
> Updated: 2026-12-25

## Overview
After a user answers a form in a chat, the form should stop taking clicks, or the same answer can be sent twice. A2UI v1.0 has no way for the agent to lock a form. We lock it in the browser instead: the form gets the HTML `inert` attribute and a fade the moment the button is clicked. This is what the upstream project's own discussion describes as the host's job, and a declarative lock is only a proposal for a later protocol version.

## What A2UI 1.0 offers
| Option | Effect | Cost |
|---|---|---|
| `deleteSurface` | The form disappears from the chat | The user's answer vanishes from view |
| `updateComponents` | The form is replaced by a read-only summary | You write the summary UI |
| `updateDataModel` plus `@checks` | A button disables itself when its check fails | Inputs stay editable; needs a server round trip, so a fast second click can slip through |

All three come from the agent and take effect after a round trip. None of them fades the form. In a local check of the v1.0 basic catalog I found no disabled or read-only property on `TextField` or `Button`.

## What the upstream project says
Issue 2932 asks how a surface's state after an action should survive a reload, especially for "one-shot surfaces" that ask one question (confirm, pick one of N).
- The reporter notes that while the page is open, "the host can disable the surface or reflect the choice". The open problem is only that this state is lost when a chat host rebuilds the page from stored messages.
- Options they list for keeping it: the agent echoes the state back with `updateDataModel`, the host snapshots the data model when the action is sent, or the host works the state out from the recorded action. None is called clearly right.
- A maintainer calls it a feature request that "will require spec changes in a future specification version after 1.0", and posts one possible 1.1 design: a `@disabled` flag on any component plus `Action.event.localUpdates`, so one click can lock sibling inputs. That is a proposal, not a released feature. Check its status before relying on it.

## What we built
- [SurfaceFrame](../../projects/ask-ui/frontend/src/SurfaceFrame.tsx) wraps every surface. When the button's action fires, the page records that surface id as answered, before the server replies, and sets `inert` on the wrapper.
- MDN: an inert element and its descendants cannot be clicked, focused or edited, and are removed from the accessibility tree. MDN also warns that "there is no visual way" to tell an inert section by default, so you must show it. We fade the form with a CSS class on the wrapper.
- A headless Chrome run against the demo agent confirmed it: after the click the form was inert and faded, a second click sent nothing, and the next question drew a new unlocked form.
- Limits: the lock lives only in the page, so it is not kept after a reload. If the server fails after the click, the form stays locked; ask again to get a fresh one.

When A2UI ships a declarative lock, replace the wrapper with it. The same note is in the component's comment.

## See Also
- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Asking the User with Forms](asking-the-user-with-forms.md)
