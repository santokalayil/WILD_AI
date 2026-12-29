---
name: versioning-and-releases
description: Use when choosing a version number, bumping a project's version, tagging a release or starting a changelog in this repo. Covers SemVer per project, tag names and the changelog format.
---

# Versioning and releases

The rules live in `AGENTS.md` (Git workflow). This skill is the procedure. If the two ever differ, `AGENTS.md` wins. The reasoning and the standards compared are in `wiki/workflow/naming-versioning-and-commit-conventions.md`.

## Pick the number
Each project has its own version in its own manifest (`pyproject.toml`, `package.json`). Use SemVer `MAJOR.MINOR.PATCH`.

| Change since the last release | Bump |
|---|---|
| Breaking change to what other code or users rely on | MAJOR, but on `0.y.z` bump MINOR |
| New feature, backward compatible | MINOR |
| Bug fix only | PATCH |

- Stay on `0.y.z` until the project is used for real. On `0.y.z` anything may change, so bump the minor for a feature or a breaking change and the patch for a fix.
- Go to `1.0.0` only when someone depends on it, and say so to the user first.
- A released version is never edited. A fix ships as a new version.
- Commit types hint at the bump: `fix` is a patch, `feat` is a minor, `!` or `BREAKING CHANGE:` is a major.

## Release steps
Only when the user asks for a release.

1. Confirm the work is merged to `develop` and tests and `pre-commit run --all-files` pass.
2. Bump the version in the project's manifest only. Python: edit `version` in `pyproject.toml`, then run `uv lock`. Node: `npm version <version> --no-git-tag-version`.
3. First release of the project: create `CHANGELOG.md` in the project folder. Later releases: move `Unreleased` entries under the new version.
4. Commit as `chore(<project>): release <version>`.
5. Tag as `<project>-v<version>`, for example `git tag -a ask-agent-v0.2.0 -m "ask-agent 0.2.0"`.
6. Pushing the commit, the tag, the PR and the merge each need the user's explicit approval.

## Changelog format (Keep a Changelog)
- File `CHANGELOG.md`, in the project folder. Newest version first, with `## [Unreleased]` on top.
- Each release: `## [0.2.0] - 2026-12-29` (ISO date).
- Group entries under Added, Changed, Deprecated, Removed, Fixed, Security. Leave empty groups out.
- Write for people, in plain words. Do not paste the git log. List breaking changes and deprecations first.
- A yanked release is marked `[YANKED]` and stays in the file.

## Names
Projects and repos are lowercase and hyphenated. A Python project imports with underscores (`ask-agent` becomes `ask_agent`).
