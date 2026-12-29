# Naming, Branching, Versioning and Commit Conventions

> Sources: Conventional Commits 1.0.0; Chris Beams, How to Write a Git Commit Message; Conventional Branch; Semantic Versioning 2.0.0, Tom Preston-Werner; Calendar Versioning, Mahmoud Hashemi; Keep a Changelog 1.1.0, Olivier Lacan; PEP 423; this repo's [AGENTS.md](../../AGENTS.md)
> Raw: [Naming and versioning conventions: excerpts](../../raw/workflow/2026-12-29-naming-versioning-conventions-sources.md)
> Updated: 2026-12-29

## Overview
Each part of a repo's day-to-day wording has a common standard: commit messages, branch names, version numbers, changelogs and package names. They fit together. Conventional Commits types map onto the SemVer bump, SemVer is what a changelog reports, and Conventional Branch reuses the commit types as branch prefixes. This article lays the standards side by side, then records what this repo adopted and why. The adopted rules live in [AGENTS.md](../../AGENTS.md), which every coding agent reads.

## The standards side by side

| Area | Standard | The core rule |
|---|---|---|
| Commit message | Conventional Commits 1.0.0 | `type(scope): description`, then an optional body and footers. `fix` is a patch, `feat` is a minor, a `!` after the type or a `BREAKING CHANGE:` footer is a major. Other types such as `docs`, `refactor`, `test`, `chore`, `build`, `ci` and `perf` are allowed. |
| Commit subject | The seven rules (Chris Beams) | Subject of 50 characters or fewer, capitalised, no full stop, imperative mood. Body wrapped at 72 characters. A subject should complete the sentence "If applied, this commit will ...". |
| Branch name | Conventional Branch | `type/description`, using only lowercase letters, numbers, hyphens and dots. Trunk branches such as `main` and `develop` carry no prefix. |
| Version number | Semantic Versioning 2.0.0 | `MAJOR.MINOR.PATCH`: incompatible change, backward-compatible feature, backward-compatible fix. `0.y.z` is initial development where anything may change. A released version is never modified. |
| Version number (alternative) | Calendar Versioning | The version is a date, such as `26.04` or `2026.08.19`. It fits projects with a large or constantly changing scope, or time-driven releases. It does not signal breaking changes. |
| Release tag | SemVer FAQ | The tag carries a `v` prefix (`v1.2.3`); the version itself is `1.2.3`. |
| Changelog | Keep a Changelog 1.1.0 | `CHANGELOG.md`, written for humans, newest first, with an `Unreleased` section on top. Groups are Added, Changed, Deprecated, Removed, Fixed, Security. Not a paste of the git log. |
| Python package name | PEP 423 and PEP 8 | The distribution name equals the project name; import names follow PEP 8. Hyphens are not legal in import names, so a hyphenated project imports with underscores. |
| Repo name | none found | No official standard was found. Lowercase and hyphenated is common practice only. |

## How they connect
- **Commit type to version bump.** A `fix` commit is a patch, a `feat` commit is a minor, and a breaking change is a major. Tools can compute the next version from the commit history if the commits follow the format.
- **SemVer to changelog.** A changelog says whether the project follows SemVer, and lists breaking changes and deprecations first because those are what a reader needs.
- **Branch type to commit type.** The branch prefix reuses the commit types, so a `feat/` branch holds `feat:` commits.
- **CalVer is the alternative, not an add-on.** It trades the breaking-change signal for a version that says how recent the release is.

## What this repo adopted
The rules are in [AGENTS.md](../../AGENTS.md) under Git workflow. The reasoning behind each:
- **Commits: Conventional Commits, subject up to 72 characters.** The 50-character guideline is the common one. We allow 72 because the `type(scope):` prefix uses part of the line. This 72 is our own choice, not part of either standard. The scope is the project folder.
- **One kind of change per commit, code and wiki apart.** Conventional Commits advises splitting a commit that fits more than one type. Earlier commits here were single long paragraphs; the new format replaces that.
- **Branches: `type/short-description` off `develop`.** `main` and `develop` stay unprefixed.
- **Versions: SemVer, one version per project.** This is a workspace of separate builds, so each project carries its own version in its own manifest. CalVer was set aside because our releases are not driven by time and a breaking-change signal is useful. The `ask-*` Python projects were already at `0.1.0` in `pyproject.toml`, which is the SemVer starting point for initial development. They stay on `0.y.z` until a project is used for real.
- **Tags: `<project>-v<version>`, only at a release.** The project prefix is our adaptation: the SemVer FAQ gives the `v1.2.3` form for a single-project repo, and this repo holds several. At the time of writing the repo has no tags.
- **Changelog: per project, from its first tag.** Until then the git history and this wiki carry the record, and a changelog nobody reads costs more than it gives.
- **Names: lowercase and hyphenated for new projects and repos.** The existing repo name `WILD_AI` does not follow this and is left as is, since renaming a public repo breaks links.

## Rules in AGENTS.md, procedure in two skills
The rules apply to every commit and every agent, so they are in [AGENTS.md](../../AGENTS.md), the file every agent always loads. A skill loads only when its description matches the request, which risks the rule being absent when a commit is made. The procedure for applying the rules is in two skills, kept in git under `.agents/skills`:
- `commit-and-pr-messages`: draft a commit from the staged diff, split mixed changes, write the PR title and body (what changed, why, tested, known limits).
- `versioning-and-releases`: pick the SemVer bump, the release steps, the `<project>-v<version>` tag and the changelog format.

They are two skills, not one, because they trigger on different requests: writing a commit or PR happens daily, cutting a release rarely. Both say that `AGENTS.md` wins if they ever differ.

## What is not checked
- No commit linter or hook enforces the format yet; it is a written rule.
- The tag format with a project prefix has not been used yet, and the release steps in the skill have not been run on a real release.

## See Also
- [The ask-* Stack: Decisions and Reasons](../agent-building/ask-stack-decisions.md)
