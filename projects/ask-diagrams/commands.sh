#!/usr/bin/env bash
# Everyday commands for ask-diagrams. Usage: ./commands.sh <command>
set -euo pipefail
cd "$(dirname "$0")"

usage() {
  cat <<'EOT'
Commands:
  install            install the OpenPencil CLI
  build <folder>     draw every diagram in src/ and write the SVGs into <folder>
  to-ask-ui          build straight into ask-ui's public folder (then rebuild ask-ui's page)
  test               build into a temporary folder and check the SVGs
EOT
}

case "${1:-help}" in
  install) npm install ;;
  build) shift; ./build.sh "$@" ;;
  to-ask-ui) ./build.sh ../ask-ui/frontend/public/diagrams ;;
  test) ./tests/smoke.sh ;;
  *) usage ;;
esac
