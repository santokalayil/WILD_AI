# WILD_AI workspace conventions

- Public repo. Never write real secrets, tokens, personal emails or private data into any tracked file. Use `.env.example` with fake values.
- Python: use `uv` (`uv add`, `uv run`, `uv sync`). Commit `uv.lock`. No pip/venv by hand. No brew.
- Each project in `projects/<name>/` is self-contained with its own `pyproject.toml` / `Cargo.toml` / `package.json` and README.
- Throwaway experiments go in `scratch/` (git-ignored). Promote to `projects/` or `research/` when worth keeping.
- Commit with the noreply identity configured in this repo. Do not push or make anything public without the user's explicit approval.
- Run `pre-commit run --all-files` before committing.

## Git workflow

- `main` is protected: no direct pushes, no force pushes. It only changes through a PR from `develop`, and the `gitleaks` check must pass.
- Work and push on `develop` (or short-lived feature branches off it). When ready, open a PR `develop` -> `main` and merge it.
