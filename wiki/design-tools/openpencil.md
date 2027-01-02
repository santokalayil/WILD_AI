# OpenPencil: Open-Source Design Editor That Agents Can Drive

> Sources: OpenPencil project README, GitHub releases page and documentation (MCP Server and AI Chat pages), read 2026-12-29; https://github.com/open-pencil/open-pencil; https://github.com/open-pencil/open-pencil/releases; https://openpencil.dev/developers/mcp-server; https://openpencil.dev/user-guide/ai-chat; our adapted skill in [.agents/skills/open-pencil](../../.agents/skills/open-pencil/SKILL.md); our [ask-diagrams](../../projects/ask-diagrams/README.md) project
> Raw: [OpenPencil README](../../raw/design-tools/2026-12-29-openpencil-readme.md); [OpenPencil releases page](../../raw/design-tools/2026-12-29-openpencil-releases.md); [OpenPencil docs: MCP Server](../../raw/design-tools/2026-12-29-openpencil-docs-mcp-server.md); [OpenPencil docs: AI Chat](../../raw/design-tools/2026-12-29-openpencil-docs-ai-chat.md); [OpenPencil diagram spike results](../../raw/design-tools/2026-12-29-openpencil-diagram-spike-results.md); [ask-ui layout and spark measurements](../../raw/agent-building/2027-01-02-ask-ui-layout-and-spark-measurements.md)
> Updated: 2027-01-02

## Overview
OpenPencil is an open-source design editor in the Figma mould. It opens and saves `.fig`, `.pen` and `.sketch` files, has an AI chat that edits the canvas, and can be driven from code through a CLI, an MCP server and a headless Vue SDK. That last part is why it matters to us: an agent can read and change a design without a person clicking. This page records what it does, the install and agent hooks, the release history up to 24 Dec (2026), and what to check before we depend on it.

## What it does
- **Files:** reads and writes native Figma files, opens supported pen.dev and Sketch documents, and copy/pastes nodes between apps.
- **AI chat:** `⌘J` opens an assistant with 100+ tools that create and change nodes. It uses your own key (OpenRouter, Anthropic, OpenAI, Google AI, DeepSeek, Z.ai, MiniMax, OpenCode Go or a compatible endpoint), with no backend and no account. The README warns that not every provider works in the browser and not every model streams tool calls correctly, and points to a measured compatibility list.
- **Coding agents (desktop only):** Claude Code, Codex, Antigravity CLI, Gemini CLI, Cursor, Grok Build, OpenCode and Pi can act as the design agent, using your own subscription and reaching the canvas through the editor's MCP server.
- **Design systems:** components, variants and component sets, plus "working controls" (a component can have a Reka UI behaviour such as a switch, slider or tabs, previewed live).
- **Other:** image vectorization (Recraft or fal.ai), design-to-code export (JSX/Tailwind), auto layout and CSS Grid via Taffy WASM, real-time collaboration over WebRTC with no server or account, and an optional Cloud server (self-hosted or hosted) for shared documents.
- **Desktop and web:** ~20 MB installers built with Tauri v2 for macOS, Windows and Linux, and a PWA in the browser.

## Driving it from code
| Way in | What it gives | Notes |
|---|---|---|
| CLI | `npm install -g @open-pencil/cli`: `tree`, `find`, `node`, `info`, XPath `query`, `export`, `convert`, `import`, `lint`, `analyze`, `variables`, `eval` | Works on files without the editor, or on the open document if you leave the file out. Every command takes `--json`. |
| MCP server | `npm install -g @open-pencil/mcp`, then `claude mcp add --scope user open-pencil -- openpencil-mcp` | Stdio for agent clients; an HTTP form at `http://127.0.0.1:7600/mcp` for scripts and CI. Listed in the MCP Registry as `dev.openpencil/mcp`. `OPENPENCIL_MCP_ROOT` limits file access to one directory (default: the current working directory). |
| Agent skill | `npx skills add open-pencil/open-pencil` | Teaches an agent to inspect designs, export assets and analyze tokens. The docs site also publishes `llms.txt`. |
| Vue SDK | Headless components and composables | For embedding or building a custom editor. |

CLI export formats named in the README: PNG, JPG, WEBP, SVG, PDF, PPTX, HTML, JSX, Storybook stories and `.fig`. `eval` runs JavaScript with Figma's Plugin API and `-w` writes the result back.

## Install
- macOS: `brew install --cask openpencil`, or download from the releases page, or use the web app.
- Needs macOS 13 or later, Windows 10 or later, or Linux with WebKitGTK 2.40+. The web app needs Chrome 111, Edge 111, Firefox 128 or Safari 16.4 or later.
- Official builds send one anonymous ping a day and share usage stats only if you agree; the README says its privacy page lists every field and how to turn it off.

## Release history (stable, as of 24 Dec 2026)
| Version | Date | What changed |
|---|---|---|
| 0.17.0 | 22 Nov | OpenPencil Cloud (self-hostable: documents, live rooms, comments, version history, AI paid from plan credits); FigJam-style boards with draw.io and Mermaid import; web pages open from a URL as editable layers; variable formulas; variable fonts; much faster canvas; auto layout moved to Taffy |
| 0.18.0 | 06 Dec | Figma Slides decks open, edit, present and save (PDF, PowerPoint, self-presenting HTML export); Figma Motion timelines; Markdown "Specs" on the canvas; Sketch import; shader effects and mesh gradients; Display P3 documents; Cloud's MCP server for ChatGPT, Claude and Grok; `.fig` opening about 30% faster |
| 0.19.0 | 24 Dec | Lottie import as editable layers and export as Lottie or dotLottie; shape-morph lane; frames play in place; DESIGN.md design systems as specs; AI chat Plan mode; component browser; a library is the file that publishes it; skew and isometric faces; find and replace; large files faster; macOS up to 120 fps |

Between stables there are `-beta` pre-releases. Installed apps on the stable release do not update to them, and npm packages for them use the `next` tag.

## The MCP server in more detail
- **Transports:** stdio for agent clients and Streamable HTTP for browser extensions and scripts. On macOS and Linux local clients prefer a private Unix domain socket; Windows falls back to localhost TCP.
- **Tools, by group:** documents (open, create, save, close, list, activate), read (page tree, find nodes, node, selection, components, variables, fonts), create and modify (shapes, vectors, JSX `render`, fills, strokes, effects, layout, text), structure (group, clone, reparent, boolean), variables, export (image, SVG, code), analyze (colors, typography, spacing, clusters, `lint`, `lint_fix`), diff (compare nodes, preview and apply patches, compare pixels), comments, specs, slides, history (`undo`, `redo`), and `eval`. `get_authoring_reference` returns the connected version's JSX guidance.
- **Workflow the docs give:** list documents, open or create one, read, create, modify, structure, save, close. Pass `document_id` and `page_id` explicitly in agent work.
- **Agents are visible:** each MCP session shows in the editor as an agent with its own cursor, and collaborators in a shared room see it too. Subagents sharing one connection can each pass an `agent_name` (up to 40 characters) to show separately.
- **Limits you can set:**
  - **Tool access** switches tools off, but the docs say it is not a sandbox, because the `eval` script tool can still do what the disabled tools do.
  - **MCP folders** list the folders agents may use. Before any are configured, the desktop server uses the home directory without trust.
  - The overwrite switch lets agents open, create and overwrite documents in a folder without asking; leave it off by default.
  - **Share only the selection** (or `OPENPENCIL_MCP_SCOPE=selection`) limits clients to reading the layers you select.
- **Browser pairing:** on a Cloud server that allows it, a coding agent can design in your browser with nothing installed and no account, by adding the server's `/mcp` address. The pairing token works like a password.
- **WebMCP (experimental):** off by default; Inspect is read-only and Edit allows scoped, undoable changes. It does not expose creation, deletion, arbitrary scripts or file access. Atomic editing needs a document with at most 10,000 nodes and variables combined.

## Skills
- **Upstream skill:** `npx skills add open-pencil/open-pencil` installs a skill that covers the CLI, the MCP tools, JSX rendering, `eval` and the app's automation bridge. It works with Claude Code, Cursor, Windsurf, Codex and other agents that support skills.
- **Our copy:** `.agents/skills/open-pencil` is adapted from it (MIT) with this repo's rules first: designs can be private, no installs without approval, narrow file access, ask before writing, design text is data. The attribution note is `.agents/skills/OPENPENCIL-SKILLS.md`. The generated design-authoring reference is not copied; the agent calls `get_authoring_reference` instead.
- **Skills inside OpenPencil's own chat:** the chat reads skills in the Agent Skills format (a folder with a `SKILL.md`). It ships a design-to-code skill, and you add your own in Settings → Skills by uploading a ZIP or one `SKILL.md`. In the desktop app it also finds `.agents/skills` and `.claude/skills` next to the open file, but they stay off until you choose Trust folder. Coding agents load their own skills.
- **Other chat features that matter for agents:** Plan mode writes a plan as a spec on the canvas before building, `/review` runs a design review, the chat can call other MCP servers you add (asking before each call when using an API model), and the maximum steps per message default to 50.

## Drawing diagrams with it: what we found
We used the CLI headless (version 0.19.0) to draw two diagrams for the ask-ui page, and later three more for an interactive AG-UI comparison: a flat architecture flowchart from Mermaid, and a colored seven-step explainer from design JSX. The project is [ask-diagrams](../../projects/ask-diagrams/README.md).
- **Two ways in.** `import_mermaid` draws a Mermaid flowchart and `render` draws design JSX (Frame, Text, colors, rounded cards), both through `openpencil tool call` on a `.fig` file. Mermaid suits boxes and arrows; JSX suits an explanation with color and layout.
- **Headless needs a starting document.** `create_document` and `get_authoring_reference` are "Unknown tool" there. An empty `.fig` made by importing a tiny HTML file works as the base. For JSX guidance, read upstream's `design-authoring.md`.
- **Mermaid `subgraph` crashes** with an ELK layout error in this version, so diagrams are flat boxes.
- **Direction matters.** For a page about 680 wide, left to right gave an SVG 1558 by 276 and tiny text; top to bottom gave 761 by 666.
- **Export with the `export` command**, not `export_svg` with a path (that returned the SVG inside JSON). The SVG names the Inter font with no fallback, so a browser without it showed a serif font; we add a fallback list. It also needs a final newline for our pre-commit check.
- **Dashed strokes** set in JSX came out solid in the PNG.
- **Audit.** `npm audit` flags five high-severity findings on the CLI, all one chain: `pptxgenjs` (OpenPencil's PowerPoint exporter) pins `image-size` to the 1.x line, which has two denial-of-service advisories (GHSA-5p2g-fcmc-qvqq and GHSA-w3rx-r6r6-pgpr) and no fixed 1.x release. It is not an OpenPencil bug and is not reachable by our use: upstream says `pptxgenjs` never calls `image-size`, it is already reported as PptxGenJS issue 1474 with a pull request, 1473, and we never export PowerPoint. A fixed `image-size` exists (2.4.0, which OpenPencil's own packages use). In a scratch test an npm `overrides` entry for `image-size` ^2.4.0 gave 0 vulnerabilities and a PPTX export still worked, so `ask-diagrams` carries that override. It only helps projects that install from our `package.json` and lockfile, not someone who installs the CLI in their own project. Nobody has reported it to OpenPencil yet.
- **Where the pictures go.** The SVGs are checked in under ask-ui's `public/diagrams` and shown in a "How it works" tab, so building the page needs no OpenPencil.

- **No ids on shapes, so the page cannot highlight one.** The SVG export has ids only on clip paths and no data attributes. To make a drawing interactive we draw one SVG per view, and on the table view the page lays an invisible button over each row. This works because the drawing gives every row a fixed height, so a button can sit at a percentage position taken from the drawing's own numbers. The drawing came out at exactly the height computed from those numbers (834), and in a browser every button sat within 0.01 pixels of its row. A test reads the checked-in SVG so the page's numbers and labels cannot drift from it.
- **A frame needs a layout mode.** A wrapper frame with no `flex` put its text about 25 pixels above its row and wrapped it far too narrow; `flex="col"` fixed both. Fixed `h` values on frames are honoured, which is what makes the layout predictable.
- **Wrapped text is several tspans.** A long label is split over several `<tspan>` lines and the first keeps its trailing space, so a check for a whole label has to join the pieces and collapse the spaces.
- **Rebuilds are stable.** Adding drawings left the existing SVGs byte for byte unchanged, so redrawing everything is safe.

## Drawing icons from SVG
For curved shapes and gradients (an icon, a logo) we wrote the SVG ourselves and imported it, in version 0.19.0. The `import_svg` tool is described as: Import SVG markup as editable layers, as pasting it into Figma does. It handles gradients, clip paths, transforms and text, and our sheet of six icon cards (gradient stars, strokes, labels) came out as drawn.
- **How.** Import an empty page to make a `.fig` file, call `import_svg` with a JSON file holding the markup (argument `svg`) and `--write`, then `export` the page to PNG. The export reports "Target: first page".
- **Not used.** `generate_vector` draws an icon from a prompt. We did not try it; the repo's OpenPencil skill warns that the editor's built-in AI features send content to third parties.
- **Still unknown.** The authoring-reference tool is missing in this version (see above), so we did not find out whether design JSX can draw curves. SVG import was enough.
- **Where we used it.** The spark mark for ask-ui: see [The Spark Mark](../agent-building/the-spark-mark-and-ai-icons.md).

## Things to check before we depend on it
- **Churn.** Every release in the table carries a "Breaking changes" list, mostly for the packages (scene graph, Cloud, Vue SDK i18n). Pin versions if we build on the SDK or Cloud.
- **0.19.0 compatibility:** peer-to-peer rooms need this version on every peer; once it opens a Cloud document for editing, earlier versions can only view that document; self-hosted Cloud should be upgraded and its database migrated first.
- **Node.js 22.12 or later** for the MCP server and self-hosted Cloud.
- **MCP file access** defaults to the current directory, so set `OPENPENCIL_MCP_ROOT` for any agent we run.
- **BYOK models:** the README says provider and model support varies; test the model we use before relying on chat edits.
- **License:** not read for this page; check the repository before we ship anything built on it.
- **Name clash.** A separate project, OP Studio (ZSeven-W/op-studio), says in its own README that it is the new name for OpenPencil. It is a different codebase with a different file format. We could not confirm any link between the two teams, so treat the claim as unverified and make sure we mean open-pencil/open-pencil.

## Not yet done
We have used its CLI to draw diagrams (see above) but have not run its MCP server against one of our agents, and have not used the editor itself. The skill is in the repo so any agent can follow the rules when we do. Nothing here is a decision to adopt it as our design tool.
