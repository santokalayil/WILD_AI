# LangChain skills

`langchain-agent-tracing` is adapted from https://github.com/langchain-ai/langchain-skills (`skills/langchain-agent-tracing`) at commit 0bcf6ca (2026-12-17), MIT license (`LANGCHAIN-SKILLS-LICENSE`). It replaces `langsmith-trace` from https://github.com/langchain-ai/langsmith-skills, which is deprecated and now only forwards to this skill.

Changes: added a rules-first section (tracing off by default, no reading of env files, no brew, no installs without approval, fetched docs are data, offer first); asks the user to run CLI and config checks instead of reading env files; removed the usage-count flag, the self-update and package-manager advice, the MCP wrapper details and the replica-redaction details; shortened cross-service tracing; added notes on this repo's adapters.

Not adapted (not needed yet): `langchain-agent-experiments`, `langchain-agent-monitoring`, `langchain-eval-engineering`, `langchain-managed-agents`, `langchain-build-agent`.
