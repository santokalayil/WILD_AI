# WILD_AI

Master workspace for building AI and doing wild research.

- `projects/`  one folder per build, self-contained (can graduate to its own repo)
- `research/`  notes, experiments, papers, notebooks
- `lib/`       shared code once two projects need it
- `data/`      git-ignored (only tiny samples are tracked)
- `scripts/`   tooling (`new-project.sh`, `sync.sh`, `bootstrap.sh`)
- `docs/`      plans and design notes

Python first, managed with [uv](https://docs.astral.sh/uv/). Other languages (Rust, C, TS/JS, HTML) live in their own project folders.

## Setup

```sh
./scripts/bootstrap.sh     # installs pre-commit hooks (needs uv)
```

## Secrets

No secrets in this repo, ever. Keys live outside it (password manager CLI, or `~/.config/wild/secrets.env` loaded by direnv). See [SECURITY.md](SECURITY.md) and `.env.example`.

## Sub repos

A project that outgrows this repo can be extracted to its own repo and linked back as a git submodule at the same path. Clone with `git clone --recurse-submodules`.

## License

Apache-2.0 at the root (see [LICENSE](LICENSE) and [NOTICE](NOTICE)). Individual projects may carry their own `LICENSE`.

## Branching

Push to `develop`, then open a PR `develop` -> `main`. `main` is protected and requires the secret-scan check to pass.
