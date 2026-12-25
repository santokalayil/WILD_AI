# Deep Agents Middleware Notes

> Sources: LangChain documentation, custom middleware, collected 2026-12-25; LangChain 1.7.1 source for the default async model-call hook
> Raw: [LangChain: Custom middleware](../../raw/agent-building/langchain-custom-middleware.md); [LangChain source: default async hook](../../raw/agent-building/langchain-source-awrap-model-call-default.md)
> Updated: 2026-12-25

## Overview
Deep Agents are built on LangChain agents, and LangChain middleware is the way to change what happens around a model call or a tool call. This is a short guide to which hook to use and the errors we hit.

## The hooks
| Style | Hook | When it runs |
|---|---|---|
| Node | `before_agent` | Before the agent starts, once per invocation |
| Node | `before_model` | Before each model call |
| Node | `after_model` | After each model response |
| Node | `after_agent` | After the agent completes, once per invocation |
| Wrap | `wrap_model_call` | Around each model call |
| Wrap | `wrap_tool_call` | Around each tool call |

- Node hooks look at the state and may return updates. A hook can end the run early by returning `jump_to: "end"`, and it must declare that with `can_jump_to=["end"]`.
- Wrap hooks receive a request and a `handler`. The docs say you decide whether the handler is called zero times (short-circuit), once (normal flow) or several times (retry logic). Use them for retries, caching and changing the request.
- To skip the real model call for one turn, a wrap hook can return a response without calling the handler. Jumping to the end instead gives a final turn, which is not the same.

## Gotchas
- **Sync hook, async run.** If you define only `wrap_model_call` and run the agent with `ainvoke` or `astream`, the default async hook raises `NotImplementedError`, saying the asynchronous implementation of `awrap_model_call` is not available. Implement the async version too, use the decorator on an async function, or run the agent synchronously.
- **Order matters.** When several middleware return state commands, they are applied inner-first, then outer, and the outermost middleware's value wins on conflicting keys. If an outer middleware retries, commands from the earlier calls are discarded.
- **Class or decorator.** Decorators suit a single hook. Use a class when you need both sync and async versions of a hook or several hooks together.

## See Also
- [LangSmith Ids and Metadata](langsmith-ids-and-metadata.md)
- [Asking the User with Forms](asking-the-user-with-forms.md)
