#!/usr/bin/env bash
# All generated dependencies and caches stay inside this checkout.
set -euo pipefail
ledgerlens_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ledgerlens_root"
export UV_CACHE_DIR="$ledgerlens_root/work/uv-cache"
export npm_config_cache="$ledgerlens_root/work/npm-cache"
export NEXT_TELEMETRY_DISABLED=1
if [[ -x work/bootstrap/node-v24.23.0-darwin-arm64/bin/node ]]; then
  export PATH="$ledgerlens_root/work/bootstrap/node-v24.23.0-darwin-arm64/bin:$PATH"
fi
npm_local() {
  if [[ -f work/bootstrap/package/bin/npm-cli.js ]]; then
    node work/bootstrap/package/bin/npm-cli.js "$@"
  else
    npm "$@"
  fi
}
uv_local() {
  if [[ -x work/bootstrap/venv/bin/uv ]]; then work/bootstrap/venv/bin/uv "$@"; else uv "$@"; fi
}
ledgerlens_command="${1:-help}"
if [[ $# -gt 0 ]]; then shift; fi
case "$ledgerlens_command" in
  setup)
    uv_local sync --project backend --frozen
    npm_local ci --prefix frontend
    ;;
  snapshot)
    docker compose up -d --wait
    backend/.venv/bin/python -m ledgerlens.ingestion.fetch
    backend/.venv/bin/python -m ledgerlens.ingestion.prepare
    backend/.venv/bin/alembic -c backend/alembic.ini upgrade head
    backend/.venv/bin/python -m ledgerlens.ingestion.load
    ;;
  build) npm_local run build --prefix frontend ;;
  preview) exec backend/.venv/bin/python -m http.server 8765 --directory frontend/out --bind 127.0.0.1 ;;
  api) exec backend/.venv/bin/uvicorn ledgerlens.api.app:app --host 127.0.0.1 --port 8000 ;;
  mcp) exec backend/.venv/bin/python -m ledgerlens.mcp.server ;;
  ask) exec backend/.venv/bin/python -m ledgerlens.agent "$@" ;;
  evaluate) exec backend/.venv/bin/python -m ledgerlens.evaluation.experiment "$@" ;;
  export)
    backend/.venv/bin/python -m ledgerlens.export.public
    backend/.venv/bin/python -m ledgerlens.export.investigations
    backend/.venv/bin/python -m ledgerlens.export.evaluations
    ;;
  check)
    LEDGERLENS_INTEGRATION=1 backend/.venv/bin/python -m pytest -q backend/tests
    npm_local run build --prefix frontend
    ;;
  browser-check)
    docker run --rm -v "$ledgerlens_root:/app" -w /app/frontend -e PLAYWRIGHT_BASE_URL=http://host.docker.internal:8765 mcr.microsoft.com/playwright:v1.65.2-noble node node_modules/@playwright/test/cli.js test "$@"
    ;;
  *) printf '%s\n' 'Usage: scripts/local.sh {setup|snapshot|build|preview|api|mcp|ask QUESTION|evaluate [OPTIONS]|export|check|browser-check}' ;;
esac
