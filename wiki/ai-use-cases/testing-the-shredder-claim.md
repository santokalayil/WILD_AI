# Testing a Viral Claim: Unshredding

> Sources: [Bruce Li, Un-Shredding the Truth](https://t.co/nN5rCMo699), 2026-12-17
> Raw: [Bruce Li](../../raw/ai-use-cases/2026-12-17-bruce-li-unshredding.md)
> Updated: 2026-12-21

## Overview
A viral post said GPT-6.3 Astra rebuilt cross-cut shredded documents from one overhead scan. Bruce Li tested this with simulated shreds. It worked when the model ran as a coding agent, and mostly failed as a single API call. The code is public ([repository](https://github.com/zbruceli/unshred-truth)).

## Results
| How the model was used | Result on fine cross-cut shreds |
|---|---|
| One API call | 5.7% of pieces placed |
| Model judging joins inside the author's own solver | 22.5% placed |
| Coding agent (Codex) | All text recovered in a sealed test |

In a three-document run with 965 pieces, the agent took about 16 minutes and returned text with 0 character errors.

## Lessons
- The harness decides which of a model's skills get used: it could write code, look at its own output and retry.
- Harness is not everything. A loop around a weak model still produces weak code.
- An agent with a shell may open the answer key. The first run was thrown out for that reason; later runs encrypted it.

## Limits
Shreds were simulated by computer. The author has not run the test on real paper, and agent runs used only Astra in Codex.

## See Also
- [ChatGPT Astra and Skydive stories](chatgpt-astra-stories.md)
