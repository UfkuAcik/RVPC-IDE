#!/usr/bin/env bash
set -euo pipefail

GUI_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FOREGROUND=0

if [ "${1:-}" = "--foreground" ] || [ "${1:-}" = "-f" ]; then
    FOREGROUND=1
fi

# Prefer dedicated virtual environment created by setup-linux.sh
if [ -x "$GUI_DIR/.venv/bin/python" ]; then
    PY="$GUI_DIR/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PY="$(command -v python3)"
else
    echo "[ERROR] Python 3 is not installed or not in PATH."
    echo "Run: \"$GUI_DIR/setup-linux.sh\" after installing python3 and python3-venv."
    exit 1
fi

if ! "$PY" -c "import PySide6, serial" >/dev/null 2>&1; then
    echo "[ERROR] Required Python packages are missing (PySide6, pyserial)."
    echo "Run: \"$GUI_DIR/setup-linux.sh\""
    echo "Or:  \"$PY\" -m pip install -r \"$GUI_DIR/requirements.txt\""
    exit 1
fi

# Keep local minichlink discoverable when compiled on Linux
export PATH="$GUI_DIR/Src/tools/minichlink:$PATH"

cd "$GUI_DIR/Src"
if [ "$FOREGROUND" -eq 1 ]; then
    exec "$PY" rvpc_gui.py
else
    nohup "$PY" rvpc_gui.py >/dev/null 2>&1 &
    disown 2>/dev/null || true
    exit 0
fi
