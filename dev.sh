#!/usr/bin/env bash
# One command for the whole demo: FastAPI on :8000, Next.js on :3000. Ctrl-C stops both.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

PY="${PYTHON:-python3}"
if [ ! -x "$ROOT/server/.venv/bin/uvicorn" ]; then
  echo "› 首次运行：创建 server/.venv 并安装依赖"
  "$PY" -m venv "$ROOT/server/.venv"
  "$ROOT/server/.venv/bin/pip" install -q -r "$ROOT/server/requirements.txt"
fi
if [ ! -d "$ROOT/web/node_modules" ]; then
  echo "› 首次运行：安装前端依赖"
  (cd "$ROOT/web" && npm install --no-audit --no-fund)
fi

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM

ENV_ARGS=()
[ -f "$ROOT/server/.env" ] && ENV_ARGS=(--env-file .env)   # optional LLM keys, see server/.env.example
(cd "$ROOT/server" && exec .venv/bin/uvicorn app.main:app --reload --port 8000 "${ENV_ARGS[@]+"${ENV_ARGS[@]}"}") &
(cd "$ROOT/web" && exec npm run dev -- --port 3000) &

echo ""
echo "  WeMuse  →  http://localhost:3000"
echo "  API     →  http://localhost:8000/docs"
echo ""
wait
