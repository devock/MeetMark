#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

# ── Python venv (optional) ────────────────────────────────────────────────────
PYTHON="${PYTHON:-python3}"

echo "[MeetMark] Vérification des dépendances Python…"
"$PYTHON" -m pip install -q -r "$BACKEND_DIR/requirements.txt"

# ── Node dependencies ─────────────────────────────────────────────────────────
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "[MeetMark] Installation des dépendances Node.js…"
  npm --prefix "$FRONTEND_DIR" install
fi

# ── Build Tailwind CSS ────────────────────────────────────────────────────────
echo "[MeetMark] Compilation Tailwind CSS…"
npm --prefix "$FRONTEND_DIR" run build:css

# ── Start Electron (gère le backend Python en interne) ───────────────────────
echo "[MeetMark] Démarrage de l'interface Electron…"
npm --prefix "$FRONTEND_DIR" start
