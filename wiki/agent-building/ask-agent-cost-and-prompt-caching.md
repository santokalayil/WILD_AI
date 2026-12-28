# ask-agent Cost: Prompt Caching and What We Changed

> Sources: Microsoft Learn, Prompt caching, Azure OpenAI documentation; LiteLLM model price table; measurements on this repo's [ask-agent](../../projects/ask-agent/README.md) project, 2026-12-28
> Raw: [ask-agent cost and prompt caching](../../raw/agent-building/ask-agent-cost-and-prompt-caching.md)
> Updated: 2026-12-29

## Overview
Every model call re-sends the whole start of the request (tool descriptions, then the system prompt, then the conversation), and the provider caches that start automatically, charging a tenth of the normal input price for what it can reuse. So our cost per turn is mostly the price of re-reading a stable start on every call, not of thinking. We measured it, then cut the start from 8921 tokens to 3861 and removed one model call from each chart or table turn. The same five turns went from $0.001295 to $0.000635, and a chart turn from $0.000377 to $0.000161. One planned saving, hiding Deep Agents' unused tools, made the agent behave worse and was turned off.

## How caching works on this model
- Nothing to switch on. Caching is automatic, and Deep Agents' own caching helper only acts for Anthropic, Bedrock and Fireworks models.
- A request is cached only if it has at least 1,024 tokens and its first 1,024 tokens are identical to an earlier request. One changed character in that part means a full miss. After that, hits continue for every 128 additional identical tokens.
- Prices from the LiteLLM table for this model: input $0.10 per million tokens, a cache read $0.01 (a tenth), a cache write $0.125 (1.25 times input), output $0.50 per million. A cold call therefore costs a little more than an uncached one, and a warm call far less.
- On newer models (GPT-5.6 and later) the cache lives at least 30 minutes by default (`prompt_cache_options.ttl`, with 12 hours also accepted, at a higher write price). Older models drop it after 5 to 10 minutes of inactivity.
- The provider's advice matches ours: stable content first, dynamic content last, conversation append-only, and watch `cached_tokens`.

## What we measured
Five real turns in two sessions, usage read from each reply.

| | Before | After (shipped) |
|---|---|---|
| Input tokens on a call | 8921 | 3861 |
| Model calls for the 5 turns | 11 | 9 |
| Total cost | $0.001295 | $0.000635 |
| A chart turn | 3 calls, $0.000377 | 2 calls, $0.000161 |

The cache already worked before the changes: a new session's first call read 8918 of 8921 tokens, because the start is identical for every user. About 90% of each call's cost was just reading the cached start, so the levers were a smaller start and fewer calls, not switching caching on. Without caching the same 11 calls would have cost about $0.0099 by our estimate.

## Where the tokens were
- The A2UI writing guide was about 5071 of the roughly 5386 tokens of system prompt (counted as characters divided by 4, so about 12% too high against the real total).
- The 18 tool descriptions were about 4761 tokens. Eight of them were Deep Agents' file and subagent tools that this agent never uses: 2530 together.

## The changes
| Change | Effect | Trade-off | Switch |
|---|---|---|---|
| Send the A2UI writing guide only when asked (default off) | Most of the system prompt gone | The model cannot write its own free-form UI; forms, charts, tables and number cards are unaffected because code draws them | `a2ui_prompt` = `"off"`, `"lean"` or `"full"` |
| End the turn after a widget is drawn | One call fewer on chart, table and number-card turns | No closing line from the model, only the sentence it wrote with the call; several widgets must be called in one step (the prompt says so) | `end_turn_after_widgets` |
| Hide Deep Agents' file and subagent tools | About a quarter of the start | **Off by default:** the model then stops asking which customer is meant (see below) | `hide_builtin_tools` |
| Guard the start in tests | A timestamp or user name in the prompt fails a test | None | n/a |
| Log a usage line per turn | A cached share you can watch | None | n/a |

## Pitfalls we hit
- **Hiding unused tools changed the model's behaviour.** For "Give me the customer details" (no name given) the agent used to ask which customer. With all nine built-in tools hidden it showed a table in almost every run: forms in 2 of 22 runs, against 18 of 24 with nothing hidden. Hiding only `task`, `execute` and `delete` gave 2 of 12, and hiding only the six file tools gave 7 of 12. The prompt settings (guide, early end) made no difference. The saving was only about $0.00003 per warm call, so the tools stay visible. Lesson: a tool list is part of how the model decides, so re-run the eval after changing it, not only the cost.
- **Ending the turn adds graph steps.** The early-end middleware adds a step to every tool round, so the old cap of 10 cut "compare both customers" short with a recursion error (3 of 3 failed). A turn needs 3 steps per round plus 4, so the cap is now 20, enough for five rounds.
- **Ending the turn needs care.** The first version looked at the last AI message, so on the next turn the old widget call and its result were still the latest AI step and the turn ended before the model ran. The check now requires that the last message is the tool result. A failed widget, or a data tool called in the same step, never ends the turn, so the model can see an error and try again.
- **The guide barely prunes.** The SDK's transformers can keep only some components and functions, but the grammar rules and examples stay, so `"lean"` is only about a fifth smaller (16935 characters against 20698). Switching the guide off is the big saving.
- **Do not shrink below 1,024 tokens.** The provider does not cache shorter requests.
- **Cold starts cost more than warm calls.** After the cache expires, the next call pays the write price. With steady traffic the start stays warm; a keep-warm ping or the 12-hour lifetime only pays off if idle gaps are frequent, so we did not add either.
- **Breakpoints are unchecked.** The provider's newer cache breakpoints could mark exactly where the stable start ends. We did not test them through LiteLLM on Azure; they would save little at this size.
- **Scripts need tracing off.** A script that runs the scripted test model with LangSmith tracing on drains the model's replies and fails oddly; set tracing off, as the test suite does.

## Watching it
- Each turn logs `turn usage` with the calls, input, cached share, cache writes, output and cost. A low cached share on a warm session means something in the start changed.
- `tests/test_prompt_start.py` checks that the system prompt and the tool list are identical on every call, for every user and session, and contain no user name, session id or time.

## Eval on the shipped config
19 scenarios, 3 fresh sessions each: scenarios 1 to 7, 10, 11, 12 and 14 to 19 passed 3 of 3. Scenario 9 (details plus an email field in one form) fails 3 of 3, as it did before every change. Scenarios 8 and 13 are the flaky ones: 8 passed 8 of 9 and 13 passed 7 of 9 over two runs. No reply was empty in 57 turns.

## See Also
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [A2UI Custom Catalogs in Practice](a2ui-slim-catalogs-and-capabilities.md)
- [ask-ui and ask-agent: Offline Eval Scenarios](ask-ui-offline-eval-scenarios.md)
