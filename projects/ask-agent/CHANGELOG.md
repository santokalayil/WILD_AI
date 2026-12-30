# Changelog

All notable changes to ask-agent are written here, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows
[Semantic Versioning](https://semver.org/). It stays on `0.y.z` until it is used for real.

## [Unreleased]

## [0.2.0] - 2026-12-30

First tagged release. Version 0.1.0 was only the number in the manifest and was never released.

### Changed
- The agent talks AG-UI only. A turn is served on `POST /ag-ui`; there is no other stream route. Anything that called an older route must move to AG-UI.

### Added
- A Deep Agent server behind a small port, so the routes do not depend on the agent. A scripted demo agent (`ASK_AGENT_DEMO=1`) runs without a model.
- Replies stream as text, with a status line for each step ("Thinking…", the tool being used, a tool's own progress lines, "Putting the answer together…").
- The agent can answer with forms and widgets drawn by the page (A2UI 1.0): a question form, charts, tables and number cards. It only uses what the page says it can draw.
- Questions go out as AG-UI interrupts and are answered by interrupt id, with a check that the answer matches the open question.
- A Skip button on every question. A skipped question tells the model the user chose not to answer. Typed text while a question is open skips it and then runs the text. Turn the button off with `allow_cancel`.
- A wrong form written by the model gets one retry, with the problem named, before the user sees it.
- Settings in `widgets.toml`: which widgets are allowed, when a choice becomes buttons instead of a dropdown, a "type another answer" box, ending the turn right after a widget, showing tools' own progress lines, and hiding Deep Agents' built-in file and sub-agent tools to save tokens.
- Each turn is logged (what came in and what went out, without the text of the user's message), and LangSmith runs carry the session and user ids.
