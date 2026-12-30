#!/usr/bin/env bash
# Everyday commands for ask-ui. Usage: ./commands.sh <command>
set -euo pipefail
cd "$(dirname "$0")"

usage() {
  cat <<'EOF'
Commands:
  install   install Python and frontend dependencies
  build     build the React page into frontend/dist
  run       serve the relay and the built page on http://localhost:8000 (needs the agent server on :9000)
  demo      start ask-agent's scripted demo agent on :9000 and then the page on :8000, with no model
  dev       API with auto-reload on :8000 plus the page on :5173 (open :5173)
  test      run the server tests and the frontend tests
  catalog   rewrite ask-agent's ask_catalog.json from the page's catalog (run after changing it)
  check     typecheck, lint and test everything
EOF
}

case "${1:-help}" in
  install)
    uv sync
    (cd frontend && npm install)
    ;;
  build)
    (cd frontend && npm run build)
    ;;
  run)
    uv run uvicorn ask_ui.server:app --port 8000
    ;;
  demo)
    (cd ../ask-agent && ASK_AGENT_DEMO=1 uv run --no-env-file uvicorn ask_agent.server:app --port 9000) &
    agent=$!
    trap 'kill "$agent" 2>/dev/null' EXIT
    uv run uvicorn ask_ui.server:app --port 8000
    ;;
  dev)
    uv run uvicorn ask_ui.server:app --port 8000 --reload &
    api=$!
    trap 'kill "$api" 2>/dev/null' EXIT
    (cd frontend && npm run dev)
    ;;
  test)
    uv run pytest -q
    (cd frontend && npm test)
    ;;
  catalog)
    (cd frontend && UPDATE_ASK_CATALOG=1 npx vitest run src/catalog.test.ts)
    ;;
  check)
    uv run pytest -q
    (cd frontend && npx tsc -b && npm run lint && npm test && npm run build)
    ;;
  help | -h | --help)
    usage
    ;;
  *)
    echo "Unknown command: $1" >&2
    usage >&2
    exit 1
    ;;
esac
