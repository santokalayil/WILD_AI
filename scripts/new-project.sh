#!/usr/bin/env bash
# usage: scripts/new-project.sh <name>   creates projects/<name> with a uv project
set -euo pipefail
name="${1:?usage: new-project.sh <name>}"
root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$root/projects/$name"
cd "$root/projects/$name"
uv init --bare --name "$name" .
printf '# %s\n' "$name" > README.md
echo "created projects/$name"
