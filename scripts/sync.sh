#!/usr/bin/env bash
# update all submodules (sub repos) to their latest remote commit
set -euo pipefail
cd "$(dirname "$0")/.."
git submodule update --init --recursive --remote
