#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "Starting PolicyPilot FastAPI backend on http://127.0.0.1:8000 ..."
backend/.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo "Starting PolicyPilot Next.js frontend on http://localhost:3000 ..."
npm --prefix frontend run dev -- -p 3000

