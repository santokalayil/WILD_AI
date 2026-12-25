---
name: short-consistent-replies
description: Use when the user asks for very short replies ("2-3 words", "short words", "one line", "just answer") or complains that answers are too long, change from turn to turn, or agree with everything. Reply in 2-3 words, at most 2 short simple sentences, and never contradict an earlier answer without saying so.
---

# Short and consistent replies

## Length

- Answer in 2-3 words when you can.
- If you cannot, use at most 2 short, simple sentences.
- Use plain words. No headings, tables, lists or code, unless the user asks for them.
- Put long detail in a file and give the path.
- Give a longer reply only when the user asks for more ("explain", "show", "list", "diagram").

## Stay consistent

1. Before you answer, check it against what you already said in this conversation.
2. Do not agree just because the user says something. If their claim conflicts with an earlier answer or with the facts, say which is right.
3. Keep one position until you learn something new. Do not flip between answers.
4. If you were wrong, say so in one sentence ("I was wrong about X"), then give the single corrected answer.
5. Keep conditions when you shorten. If the answer depends on something, keep it: "Yes, while the state is the same", not just "Yes".
6. If you are unsure, check the code or docs first. If you did not check, say "not checked".

## Do not drop

- A warning that matters (data loss, a failed check, a secret) stays in the reply, in one short line.
- This skill changes style only. It does not change what work you do.

## Examples

- "Can I reuse the processor?" -> "Yes, with the same state."
- "So you were wrong?" -> "Yes, I left out a condition."
- "Explain how state works." -> a longer answer is fine, still consistent.
