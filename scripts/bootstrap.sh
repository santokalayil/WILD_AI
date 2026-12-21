#!/usr/bin/env bash
set -euo pipefail
command -v uv >/dev/null || { echo "install uv first: https://docs.astral.sh/uv/"; exit 1; }
uv tool install pre-commit
pre-commit install
echo "ready."
