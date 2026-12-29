# OpenPencil: Open-Source Design Editor That Agents Can Drive

> Sources: OpenPencil project README and GitHub releases page (open-pencil/open-pencil), read 2026-12-29; https://github.com/open-pencil/open-pencil; https://github.com/open-pencil/open-pencil/releases
> Raw: [OpenPencil README](../../raw/design-tools/2026-12-29-openpencil-readme.md); [OpenPencil releases page](../../raw/design-tools/2026-12-29-openpencil-releases.md)
> Updated: 2026-12-29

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

## Things to check before we depend on it
- **Churn.** Every release in the table carries a "Breaking changes" list, mostly for the packages (scene graph, Cloud, Vue SDK i18n). Pin versions if we build on the SDK or Cloud.
- **0.19.0 compatibility:** peer-to-peer rooms need this version on every peer; once it opens a Cloud document for editing, earlier versions can only view that document; self-hosted Cloud should be upgraded and its database migrated first.
- **Node.js 22.12 or later** for the MCP server and self-hosted Cloud.
- **MCP file access** defaults to the current directory, so set `OPENPENCIL_MCP_ROOT` for any agent we run.
- **BYOK models:** the README says provider and model support varies; test the model we use before relying on chat edits.
- **License:** not read for this page; check the repository before we ship anything built on it.
- **Name clash.** A separate project, OP Studio (ZSeven-W/op-studio), says in its own README that it is the new name for OpenPencil. It is a different codebase with a different file format. We could not confirm any link between the two teams, so treat the claim as unverified and make sure we mean open-pencil/open-pencil.

## Not yet done
We have not installed it or run its MCP server against one of our agents. Nothing here is a decision to adopt it.
