---
name: new-project
description: Create a new self-contained project in this workspace (uv-managed Python by default). Use when the user wants to start a new build or experiment.
---

1. Ask for a short kebab-case name if not given.
2. Run `scripts/new-project.sh <name>`.
3. Add a one-paragraph goal to `projects/<name>/README.md`.
4. For non-Python projects, create the folder by hand with its own manifest (`Cargo.toml`, `package.json`, `Makefile`) and README.
5. Never add secrets; use `.env.example` with fake values.
