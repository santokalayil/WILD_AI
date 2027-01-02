# Changelog

All notable changes to ask-ui are written here, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows
[Semantic Versioning](https://semver.org/). It stays on `0.y.z` until it is used for real.

## [Unreleased]

### Added
- A new look for the chat page, with a theme switch. A dock sits at the bottom and a list of chats at the left (a dot at the top opens it on a phone); charts, tables and numbers that arrive together sit side by side in one card. Five themes: Flat (default), Neumorphism, Night, Glass and Dark minimal; the choice is remembered in the browser. `?theme=classic` opens the old page. Tasks, Files and Devices are dock places reserved for later. The chat list lives in the page, so a reload starts again.
- A Settings tab, in place of the "Devices" placeholder, with two pickers: the look (which moved here from the foot of the chat list) and the layout. The layout decides where the tabs sit on a wide screen: Automatic (the default) and Side rail put them in a strip at the left, which frees the bottom of the page and lets the chat cards use the full height; Bottom dock keeps the old dock. From 900 px wide up only; a phone or a narrow window always gets the bottom dock, whatever is chosen. The choice is kept in the browser, and `?layout=auto|rail|dock` sets it for one visit.
- The starter questions on an empty chat are now a page setting (`starters` in `config.ts`), not text inside `App.tsx`: a client's build passes its own list to `readConfig`, and `?starters=A|B` or `?starters=off` changes them for one visit.
- Who says what. A sub-agent's words now show in the chat as their own message with the agent's name and icon above it, and its reasoning summary is listed under its name next to the main agent's. Two sub-agents at once stay two separate messages. The names come from AG-UI's own sub-agent events (`SUBAGENT_STARTED`, and `subagentRunId` on what each run says).
- Runs of the same sub-agent are numbered. When the agent asks one sub-agent twice in a turn (say, one question per customer), the two messages and their reasoning read "sales-analyst #1" and "sales-analyst #2", in the order the runs began. A name that ran once stays plain, and the count starts again on the next question. The page does this from the run ids, because the name in AG-UI's start event is the agent's, shared by every run of it.
- A list of the turn's tool calls inside its block: each call is a folded row with the tool's name and, for a sub-agent's call, the run that made it ("get_sales · sales-analyst #1"); opened, it shows the arguments and what the tool gave back, as plain text. It comes from AG-UI's `TOOL_CALL_*` events. On by default; `?calls=off` hides it for one visit and `showToolCalls` in `config.ts` changes the default. The agent has its own switches (`tool_calls`, `tool_results` in its `widgets.toml`), since the results can hold customer data.
- Each reasoning summary has its own fold, because a summary can run to a long paragraph. It is open while the agent works, so it can be read live, and folded when the run ends; the label line (who thought it) stays and one click opens the words.
- What each run was asked is shown next to its name, in its message and in the reasoning list ("sales-analyst #1 · kunjumon"), when the agent sends it in the start event's `metadata.task`. A run with no question shows just its name.
- Every step line now has an icon for what it is: a tool call, asking a sub-agent, the model thinking, or a progress update from a tool. A line the agent gave no kind for gets a plain dot.

### Changed
- The mark above "What shall we look at?" on an empty chat is now a spark (a big four-point star and a small one, violet to blue) in place of the glowing ball. It is drawn as a small picture in `Spark.tsx`, so each chat has its own gradient.
- The small glowing dot beside the "ask-ui" title, and the round chat-list button on a phone, now show the same spark instead of a dot. Its shape is defined once in `theme.css` (`--spark-mask`), so the three places stay the same.

### Fixed
- A markdown table in the agent's reply is now drawn as a table. It showed as one line of pipe characters, because plain markdown has no tables; the page now also reads GitHub-style markdown (`remark-gfm`), which adds tables, strikethrough and task lists. Raw HTML, images and unsafe links stay blocked, inside tables too.
- Every tool call row now says who made it. The main agent's calls (`get_sales`, `task`) used to carry no label while a sub-agent's said "sales-analyst #1", so two rows named `get_sales` could not be told apart. The main agent's calls now say "Agent", the same name its reasoning has.
- A tool call is now drawn where it arrived among the steps and the reasoning, not in one list under all of them. Before, `get_sales`, `get_customer_details` and the sub-agent calls were pushed to the bottom of the block, away from the steps they belonged to. Calls with no step between them share one list, and a call and a reasoning block that arrived together keep their order.
- A reasoning summary is now drawn where it began among the steps. It used to be drawn under all of them, so a summary that appeared after two steps was pushed down by every step that came later, and the order on screen was not the order things happened. Each summary now remembers how many steps were kept when it began, and later steps go below it. The tool-call list stays below the whole timeline.
- Steps that come after some of the agent's words now go in a new block below those words, so the chat reads in the order things happened. Before, the words were pushed down by steps added to the block above them.
- Typing while a question is open still skips that question first, but the agent's reply to the skip ("the selection was canceled") and its steps are no longer shown. You typed something else and want the answer to that. If the skip makes the agent ask something new, or fails, what it said is shown after all.

## [0.3.0] - 2026-12-30

### Added
- What the agent did in a turn (its steps and the reasoning summary) now sits inside the chat, in a block just above that turn's answer or widget: open and live while it works, folded to one line after, and kept for the rest of the visit. `?progress=bottom` brings back the single box above the message box, and `?progress=off` shows nothing. A block keeps every tool step of its turn; the bottom box still keeps the last four.
- The page shows the model's reasoning summary when the agent sends one (AG-UI `REASONING_*` events): a "Reasoning summary" box that is open while the agent works and closed after, until the next question. `?reasoning=off` hides it for one visit. The summary arrives as a short burst just before the answer, not during the wait.

## [0.2.0] - 2026-12-30

First tagged release. Version 0.1.0 was only the number in the manifest and was never released.

### Changed
- The page and the server talk AG-UI only. The server is a plain relay to the agent server, and the page's own stream is gone.

### Added
- A chat page where the agent answers with text as it streams, and with forms, charts, tables and number cards drawn from A2UI 1.0. Markdown in replies is drawn safely.
- A question form locks after the user answers or skips it, so it cannot be answered twice. Typed text while a question is open skips it and then sends the text.
- A short list of finished steps near the message box, with "Thinking…" and similar lines shown only while they last.
- Widgets fade in one after another. Turn it off with `?stagger=off` in the page address.
- A "How it works" tab, kept apart from the chat, with the architecture picture and step-by-step explainers: where AG-UI, A2UI, A2A and MCP sit, AG-UI against our earlier own stream, and OpenUI against A2UI.
- `commands.sh` to run, build and test the page and the server.
