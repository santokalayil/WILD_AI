# WILD_AI: master workspace plan (scratch notes)

Status: ideas only. Nothing is initialized yet (no git repo, no files besides this one).
Date: 2026-12-21

## 1. What this repo is for

WILD_AI is the master workspace for building AI and doing wild research.

- **Build:** AI projects, agents, tools, experiments.
- **Research:** notes, papers, notebooks, ideas that may or may not turn into projects.
- **Hub:** one place that holds everything and can link out to separate sub repos when a project grows up.
- **Public:** meant to be a public repo, so it must be safe from credential leaks from day one.

## 2. Credential safety (top priority)

Public git history is permanent. A leaked key can't be deleted, only rotated. So three layers:

1. **Secrets live outside the repo.**
   - Password manager CLI (1Password `op run` or Bitwarden), or `direnv` loading from `~/.config/wild/secrets.env`.
   - Code only reads environment variables.
   - Commit `.env.example` with fake values. Real `.env*` files are git-ignored.
2. **Block secrets at three points.**
   - Local pre-commit hook running `gitleaks`.
   - GitHub Actions `gitleaks` scan on every push and PR.
   - GitHub secret scanning and push protection (free on public repos).
3. **Small blast radius.**
   - One scoped, rotatable API key per project, with spend limits.
   - GitHub noreply email for commits, so the real address isn't in public history.
   - 2FA and signed commits. Protect `main`.

Also: scan before the first commit. Create the GitHub repo **private first**, turn on protections, then flip to public after checking.

## 3. Proposed layout

```
WILD_AI/
├── README.md            # what this is, how it's organized
├── LICENSE              # Apache-2.0 (decided)
├── SECURITY.md          # "never commit secrets", plus how to report issues
├── CLAUDE.md            # conventions for Claude Code in this workspace
├── .gitignore  .gitattributes  .gitleaks.toml  .pre-commit-config.yaml
├── .env.example
├── .github/workflows/secret-scan.yml
├── projects/            # one folder per build, each self-contained
├── research/            # notes, experiments, papers (markdown + notebooks)
├── lib/                 # shared code once two projects need it
├── data/                # git-ignored except tiny samples
├── scratch/             # git-ignored sandbox for wild experiments
└── scripts/             # bootstrap, new-project.sh, sync.sh
```

Note: `scratch/` is meant to be git-ignored, so this PLAN.md will not be committed unless it is moved elsewhere (for example `research/` or `docs/`).

## 4. Sub repos

Yes, the master can link to other repos.

| Option | How it works | Best for |
|---|---|---|
| Git submodules | Master pins each sub repo to an exact commit | Projects that become standalone or reusable |
| Gitignored clones plus manifest | `repos.yaml` lists sub repos, `scripts/sync.sh` clones or pulls | Many repos, some private, no pinning overhead |
| Plain monorepo folders | Everything is just folders | Early experiments |

**Recommendation:** monorepo folders by default. When a project outgrows `projects/`, extract it to its own repo and put a submodule at the same path.

Safety with sub repos:
- A private sub repo in a public master only shows its URL and commit hash. Don't give private repos revealing names.
- Sub repos don't inherit the master's `.gitignore`, hooks or CI. `scripts/new-project.sh` should copy `.gitleaks.toml`, the pre-commit config and the workflow into each new repo.
- Secrets stay in the external store, never in any repo.
- Clone with `git clone --recurse-submodules`. Update with `git submodule update --remote`. `scripts/sync.sh` hides the commands.

## 5. Stack

- Python: `uv` workspace, one `pyproject.toml` per project.
- JS/TS: `pnpm` workspaces, only when needed.
- Notebooks: `nbstripout` so output cells don't leak data or keys.
- `.gitignore` covers: `.env*`, `*.pem`, `*.key`, notebook checkpoints, model weights, datasets, `node_modules`, `.venv`, `.DS_Store`. Use Git LFS or external storage for large files.

## 6. Setup plan (steps)

1. `git init -b main`; add `.gitignore`, `.gitattributes`, `.env.example`.
2. Add `README`, `LICENSE`, `SECURITY.md`, `CLAUDE.md`.
3. Create the folder skeleton with `.gitkeep` files.
4. No brew. `uv tool install pre-commit`; the `gitleaks` hook runs through pre-commit (it fetches its own build), with `detect-secrets` (`uv tool install detect-secrets`) as a pure-Python fallback. CI also runs gitleaks, so nothing has to be installed globally.
5. Add the GitHub Actions secret-scan workflow.
6. Add `scripts/new-project.sh` and `scripts/sync.sh`.
7. Run a full scan, then make the first commit.
8. Create the GitHub repo as **private** with `gh`; enable secret scanning and push protection; push; flip to public after checking.

Tooling check on this machine: `git`, `gh`, `uv`, `node`, `pipx`, `cargo`, `docker` are installed. `gitleaks` and `pre-commit` are not. Brew exists but we deliberately avoid it (slow, uses disk).

## 7. Decisions made

- License: **Apache-2.0** for the root (explicit patent grant). Individual projects may use their own `LICENSE` if needed.
- Language: **Python-first**, managed with **`uv`** (workspace, `uv.lock` committed, `.venv` ignored). Other languages per project in their own folders:
  - Rust: `cargo` (installed), one `Cargo.toml` per crate; Python bindings via `maturin`.
  - TS/JS: `pnpm`, added when the first TS project appears.
  - C: `Makefile` or `CMake` per project.
  - HTML: plain static folders.
  - Extra ignores: `target/`, `build/`, `*.o`, `node_modules/`.
- **No brew.** Install tools with `uv tool install`, `pipx`, `cargo install`, or run via `docker` / CI.
- Apache-2.0 needs a `NOTICE` file at the root (attribution).

## 8. Still open

- Repo name and owner: `WILD_AI` under the personal GitHub account?
- Default if no answer: private `WILD_AI` repo, stop before anything goes public.
