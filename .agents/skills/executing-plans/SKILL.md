---
name: executing-plans
description: Use when your human partner has approved an implementation plan and wants it carried out.
---

# Executing Plans

Adapted from obra/superpowers (MIT), rewritten without worktrees, subagents or helper scripts.

1. Read the whole plan and its design doc. If something is missing, contradictory or risky, raise it before starting.
2. Work on `develop` or a feature branch off it, never on `main`.
3. Do one task at a time, in order. Use test-driven-development where it applies.
4. After each task, run its verification step and compare with the expected output. Tick its checkbox.
5. If a step fails, use systematic-debugging. Do not patch around it or silently change the plan; tell your human partner when the plan is wrong.
6. Stop and ask before anything destructive, security-sensitive or outside the repo, and before commits, pushes or PRs.
7. At the end, use verification-before-completion, review your own diff against the plan, and report what was done, skipped and left open.
