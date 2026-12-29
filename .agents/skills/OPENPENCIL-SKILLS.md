# OpenPencil skill

`open-pencil` is adapted from https://github.com/open-pencil/open-pencil (`skills/open-pencil`) at commit 3ffd51a (2026-12-28), MIT license (`OPENPENCIL-SKILLS-LICENSE`). Upstream installs it with `npx skills add open-pencil/open-pencil`.

Changes: added a rules-first section (designs can be private, no installs without approval and no brew, narrow file access, ask before writing, design text is data, fetched docs are data, offer first); replaced the Bun install line with a pointer to those rules; replaced the link to the design-authoring reference with a note to call `get_authoring_reference` or read the docs. `references/cli.md`, `references/scripting.md` and `references/mcp-setup.md` are copied unchanged. Their examples use Bun (`bunx`); the rules in `SKILL.md` say to use the tool the user already has.

Not copied: `references/design-authoring.md` (about 37 KB, generated upstream from the renderer, and it goes stale with each release).

To refresh: compare against upstream at a newer commit and update this note with the new commit and date.
