#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "=========================================================="
echo " SirkularTrace - Purwarupa TKT 3-4 Circular Economy Stack "
echo "=========================================================="

if [ ! -x "$BACKEND_DIR/.venv/bin/python" ]; then
  echo "[1/4] Membuat virtual environment Python di /backend/.venv..."
  python3 -m venv "$BACKEND_DIR/.venv"
  "$BACKEND_DIR/.venv/bin/pip" install -r "$BACKEND_DIR/requirements.txt"
else
  echo "[1/4] Virtual environment Python terdeteksi."
fi

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "[2/4] Menginstal paket npm di /frontend..."
  (cd "$FRONTEND_DIR" && npm install)
else
  echo "[2/4] Paket node_modules frontend terdeteksi."
fi

echo "[3/4] Menjalankan Backend FastAPI pada http://127.0.0.1:8000 ..."
(cd "$BACKEND_DIR" && "$BACKEND_DIR/.venv/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

cleanup() {
  echo ""
  echo "Menghentikan proses Backend FastAPI (PID: $BACKEND_PID)..."
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

sleep 2
echo "[4/4] Menjalankan Frontend Next.js pada http://localhost:3000 ..."
cd "$FRONTEND_DIR"
npm run dev
